"""Filtered question-chunk retrieval with RRF and an offline TF-IDF baseline."""

import math
import os
import re
from collections import Counter

from bank import curated
from core import Base
from openai import OpenAIError
from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Column, Integer, String, Text, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert


class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True)
    prompt = Column(Text, nullable=False)
    category = Column(String, nullable=False, index=True)
    difficulty = Column(String, nullable=False)
    roles = Column(JSON, nullable=False)
    concepts = Column(JSON, nullable=False)
    reference = Column(Text, nullable=False)
    rubric = Column(String, nullable=False)
    embedding = Column(JSON().with_variant(Vector(1536), "postgresql"))
    embedding_model = Column(String)


class BankSeed(Base):
    __tablename__ = "bank_seeds"
    version = Column(Integer, primary_key=True)


def seed_bank(session):
    """Insert only once so later editorial changes and deletions survive restarts."""
    ins = pg_insert if session.get_bind().dialect.name == "postgresql" else sqlite_insert
    claimed = session.scalar(
        ins(BankSeed).values(version=1).on_conflict_do_nothing().returning(BankSeed.version)
    )
    if claimed:
        session.execute(
            ins(Question).values(curated()).on_conflict_do_nothing(index_elements=["id"])
        )
        if session.get_bind().dialect.name == "postgresql":
            # Explicit seed IDs do not advance a serial sequence.
            from sqlalchemy import text

            session.execute(
                text(
                    "SELECT setval(pg_get_serial_sequence('questions','id'), (SELECT max(id) FROM questions))"
                )
            )
    session.commit()


def question_dict(q):
    return {
        key: getattr(q, key)
        for key in (
            "id",
            "prompt",
            "category",
            "difficulty",
            "roles",
            "concepts",
            "reference",
            "rubric",
        )
    }


def chunk(q):
    return " ".join([q.category, q.prompt, *q.concepts, q.reference])


def tokens(text):
    return re.findall(r"[\w+#]+", text.lower())


def lexical_rank(query, chunks):
    counts = {i: Counter(tokens(doc)) for i, doc in chunks.items()}
    df = Counter(t for counter in counts.values() for t in counter)
    query_terms = Counter(tokens(query))

    def weight(t, freq):
        return (1 + math.log(freq)) * (1 + math.log((len(chunks) + 1) / (df[t] + 1)))

    def score(counter):
        dot = sum(
            weight(t, n) * weight(t, query_terms[t]) for t, n in counter.items() if t in query_terms
        )
        norm = math.sqrt(sum(weight(t, n) ** 2 for t, n in counter.items()))
        return dot / (norm or 1)

    return sorted(chunks, key=lambda i: (-score(counts[i]), i))


def rrf(rankings):
    totals = Counter()
    for ranking in rankings:
        for rank, ident in enumerate(ranking, 1):
            totals[ident] += 1 / (60 + rank)
    return sorted(totals, key=lambda i: (-totals[i], i))


def embed(texts):
    from openai import OpenAI

    model = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    res = OpenAI(timeout=15, max_retries=0).embeddings.create(
        input=texts, model=model, dimensions=1536
    )
    return [item.embedding for item in sorted(res.data, key=lambda item: item.index)]


def index_bank(session):
    """Explicit opt-in operation sending curated public material to the embedding API."""
    model = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    rows = list(session.scalars(select(Question).order_by(Question.id)))
    for start in range(0, len(rows), 32):
        group = rows[start : start + 32]
        vectors = embed([chunk(q) for q in group])
        for q, v in zip(group, vectors, strict=True):
            q.embedding, q.embedding_model = v, model
    session.commit()
    return len(rows)


def rank_questions(session, query, rows, *, allow_semantic=True):
    if not rows:
        return [], "Empty candidate set"
    portable = lexical_rank(query, {q.id: chunk(q) for q in rows})
    if session.get_bind().dialect.name != "postgresql":
        return portable, "Local TF-IDF"
    ids = [q.id for q in rows]
    vector = func.to_tsvector(
        "english", Question.prompt + " " + Question.reference + " " + Question.category
    )
    ts_query = func.plainto_tsquery("english", query)
    lexical = list(
        session.scalars(
            select(Question.id)
            .where(Question.id.in_(ids), vector.op("@@")(ts_query))
            .order_by(func.ts_rank_cd(vector, ts_query).desc(), Question.id)
        )
    )
    ranks = [lexical, portable]
    model = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    if (
        allow_semantic
        and any(q.embedding_model == model and q.embedding is not None for q in rows)
        and os.getenv("OPENAI_API_KEY")
    ):
        try:
            embedding = embed([query])[0]
        except (OpenAIError, ValueError, TypeError, AttributeError, IndexError):
            return rrf(ranks), "PostgreSQL full text + TF-IDF (embedding provider unavailable)"
        distance = Question.embedding.op("<=>")(func.cast(embedding, Vector(1536)))
        semantic = list(
            session.scalars(
                select(Question.id)
                .where(
                    Question.id.in_(ids),
                    Question.embedding_model == model,
                    Question.embedding.is_not(None),
                )
                .order_by(distance, Question.id)
            )
        )
        ranks.append(semantic)
        return rrf(ranks), "RRF (PostgreSQL full text, TF-IDF, pgvector cosine)"
    return rrf(ranks), "PostgreSQL full text + TF-IDF"


if __name__ == "__main__":
    from core import db

    gen = db()
    try:
        print(f"Indexed {index_bank(next(gen))} curated questions.")
    finally:
        gen.close()
