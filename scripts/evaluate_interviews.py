"""Offline evaluation on synthetic hand-labeled prompts and paired answers."""

import argparse
import json
import math
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api"))

from bank import curated
from interview_evaluation import RUBRICS, evaluate, offline, weighted
from retrieval import lexical_rank

DATA = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "interview_eval.json"


def ranking_metrics(examples, rank):
    rows = []
    for example in examples:
        ranked = rank(example["query"])
        positions = [idx + 1 for idx, id_ in enumerate(ranked) if id_ in example["relevant"]]
        recall = sum(p <= 5 for p in positions) / len(example["relevant"])
        dcg = sum(1 / math.log2(p + 1) for p in positions if p <= 5)
        ideal = sum(1 / math.log2(p + 1) for p in range(1, min(5, len(example["relevant"])) + 1))
        rows.append(
            (
                1 / min(positions) if positions else 0,
                sum(p <= 5 for p in positions) / 5,
                recall,
                dcg / ideal,
            )
        )
    return dict(
        zip(
            ["MRR", "Precision@5", "Recall@5", "nDCG@5"],
            [round(mean(col), 3) for col in zip(*rows, strict=True)],
            strict=True,
        )
    )


def run(live=False):
    dataset = json.loads(DATA.read_text())
    bank = {q["id"]: q for q in curated()}
    docs = {
        k: " ".join([q["category"], q["prompt"], *q["concepts"], q["reference"]])
        for k, q in bank.items()
    }
    pairs = dataset["answer_pairs"]

    def baseline(q, a):
        return weighted(offline(q, a)["dimensions"], RUBRICS[q["rubric"]])

    def accuracy(fn):
        return round(
            mean(
                fn(bank[p["question_id"]], p["stronger"]) > fn(bank[p["question_id"]], p["weaker"])
                for p in pairs
            ),
            3,
        )

    results = {
        "retrieval_queries": len(dataset["retrieval"]),
        "answer_pairs": len(pairs),
        "local_tfidf": ranking_metrics(dataset["retrieval"], lambda q: lexical_rank(q, docs)),
        "local_pairwise_accuracy": accuracy(baseline),
        "provider_comparison": "UNAVAILABLE · offline run",
    }
    if live:
        from core import SessionLocal
        from retrieval import Question, rank_questions
        from sqlalchemy import select

        with SessionLocal() as s:
            rows = list(s.scalars(select(Question).where(Question.id.in_(list(bank)))))

            def live_rank(query):
                ranking, method = rank_questions(s, query, rows)
                if "pgvector cosine" not in method:
                    raise RuntimeError(
                        "Provider comparison requires PostgreSQL and a populated compatible vector index."
                    )
                return ranking

            def live_score(q, a):
                result = evaluate(q, a, allow_ai=True)
                if not result["provider"].startswith("OpenAI"):
                    raise RuntimeError("Provider assessment unavailable; cannot compare.")
                return result["score"]

            results["hybrid"] = ranking_metrics(dataset["retrieval"], live_rank)
            results["provider_pairwise_accuracy"] = accuracy(live_score)
            results["provider_comparison"] = "Complete"
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--live",
        action="store_true",
        help="Send synthetic fixtures to configured providers; API usage charges may apply.",
    )
    print(json.dumps(run(p.parse_args().live), indent=2))
