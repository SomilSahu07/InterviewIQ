"""Authenticated interview state machine with immutable evidence snapshots."""

import os
from datetime import datetime, timedelta
from typing import Annotated, ClassVar, Literal

from bank import LEVELS, ROLES
from core import Base, User, current_user, db, now, pdf_report
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from interview_evaluation import evaluate, speech_metrics
from mcq import choices
from openai import OpenAIError
from provider import StructuredProvider
from pydantic import BaseModel, ConfigDict, Field, field_validator
from retrieval import Question, question_dict, rank_questions
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    select,
)
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError
from views import InterviewView
from workspace_coaching import interview_tip

router = APIRouter(prefix="", tags=["Interview practice"])


class Interview(Base):
    __tablename__ = "interviews"
    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = Column(String, nullable=False, default="CREATED")
    role = Column(String, nullable=False)
    type = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False, default=now)
    completed_at = Column(DateTime)
    config = Column(JSON, nullable=False)
    current = Column(JSON)
    history = Column(JSON, nullable=False, default=list)
    score = Column(Float)
    version = Column(Integer, nullable=False, default=1)
    __mapper_args__: ClassVar = {"version_id_col": version}


class InterviewConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: str = "Software Engineer"
    type: Literal["Technical", "HR", "Behavioral", "Resume-Based", "Mixed"] = "Technical"
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    count: int = Field(default=5, ge=1, le=12)
    duration: int = Field(default=20, ge=1, le=120)
    source: Literal["Question bank", "Resume", "Job description", "Combined"] = "Question bank"
    allow_ai: bool = False
    mode: Literal["Text", "Voice", "MCQ"] = "Text"
    category: str | None = Field(default=None, max_length=80)
    question_ids: list[Annotated[str, Field(pattern=r"^[1-9][0-9]{0,9}$")]] | None = Field(
        default=None, max_length=200
    )

    @field_validator("role")
    @classmethod
    def known_role(cls, v):
        if v not in ROLES:
            raise ValueError("Select a supported interview role")
        return v


class AnswerInput(BaseModel):
    question_id: str = Field(min_length=1, max_length=80)
    answer: str = Field(min_length=1, max_length=12000)
    duration_seconds: float | None = Field(default=None, ge=0.001, le=7200, allow_inf_nan=False)

    @field_validator("answer")
    @classmethod
    def nonempty(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Enter an answer")
        return value


def snapshot(session, user_id, cfg):
    if cfg.question_ids is not None:
        return []
    source = "Resume" if cfg.type == "Resume-Based" else cfg.source
    if source == "Question bank":
        return []
    from practice import JobMatch, Resume

    contexts = []
    if source in ("Resume", "Combined"):
        resume = session.scalar(
            select(Resume).where(Resume.user_id == user_id).order_by(Resume.id.desc()).limit(1)
        )
        if resume:
            for item in resume.analysis.get("questions", [])[:60]:
                if isinstance(item, dict) and item.get("question") and item.get("source"):
                    contexts.append(
                        {
                            "kind": "Resume",
                            "evidence": str(item["source"])[:500],
                            "prompt": item["question"],
                        }
                    )
        if source == "Resume" and not contexts:
            raise HTTPException(
                422, "Upload and analyze a resume with project or skill evidence first."
            )
    if source in ("Job description", "Combined"):
        job = session.scalar(
            select(JobMatch)
            .where(JobMatch.user_id == user_id)
            .order_by(JobMatch.id.desc())
            .limit(1)
        )
        if job:
            for r in job.analysis.get("requirements", [])[:50]:
                if r.get("skill"):
                    evidence = str(r.get("source") or r["skill"])[:500]
                    contexts.append(
                        {
                            "kind": "Job description",
                            "evidence": evidence,
                            "prompt": f"Your target role mentions {r['skill']}. How would you apply it to a concrete task and evaluate the result?",
                            "skill": r["skill"],
                        }
                    )
        if source == "Job description" and not contexts:
            raise HTTPException(422, "Analyze a target job with identifiable requirements first.")
    if cfg.type in ("HR", "Behavioral"):
        # These prompts are derived from an excerpt, so use each excerpt once.
        contexts = list({(c["kind"], c["evidence"]): c for c in contexts}.values())
    else:
        contexts = list({c["prompt"]: c for c in contexts}.values())
    if source == "Combined":
        from itertools import zip_longest

        resume_items = [c for c in contexts if c["kind"] == "Resume"]
        job_items = [c for c in contexts if c["kind"] == "Job description"]
        contexts = [c for pair in zip_longest(resume_items, job_items) for c in pair if c]
    return contexts


def public_question(q):
    return {
        k: q.get(k)
        for k in (
            "id",
            "prompt",
            "category",
            "difficulty",
            "reason",
            "source_ids",
            "source_evidence",
            "grounding_excerpt",
            "generation_provider",
            "asked_at",
        )
    }


def output(s):
    return {
        **{
            k: v
            for k, v in s.config.items()
            if k not in ("contexts", "prior_gaps", "question_ids", "prior_ids")
        },
        "id": s.id,
        "status": s.status,
        "role": s.role,
        "type": s.type,
        "created_at": s.created_at.isoformat() + "Z",
        "deadline": (s.created_at + timedelta(minutes=s.config["duration"])).isoformat() + "Z",
        "completed_at": s.completed_at.isoformat() + "Z" if s.completed_at else None,
        "score": s.score,
        "current": (
            public_question(s.current)
            | ({"choices": choices(s.current)} if s.config["mode"] == "MCQ" else {})
        )
        if s.current
        else None,
        "history": s.history,
    }


def target_difficulty(start, last):
    if not last:
        return start
    score = last["evaluation"]["score"]
    index = LEVELS.index(last["question"]["difficulty"])
    return LEVELS[max(0, min(2, index + (1 if score >= 75 else -1 if score < 45 else 0)))]


def choose_question(session, s):
    cfg, hist = s.config, s.history
    previous = hist[-1] if hist else None
    difficulty = target_difficulty(cfg["difficulty"], previous)
    used = {h["question"]["id"] for h in hist}
    gap = previous["evaluation"]["missing_concepts"] if previous else []
    # At most one clarification per base question, followed by exploration.
    if (
        previous
        and cfg["mode"] != "MCQ"
        and cfg["question_ids"] is None
        and previous["evaluation"]["score"] < 50
        and gap
        and not previous["question"]["id"].startswith("follow-")
    ):
        q = previous["question"]
        focus = str(gap[0])[:120]
        excerpt = previous["answer"].split(".")[0][:130]
        prompt = f"You mentioned “{excerpt}”. How does {focus} affect your reasoning in the previous example?"
        if q["rubric"] in ("Behavioral", "HR"):
            prompt = f"You said “{excerpt}”. Could you expand on {focus} using a specific detail from that experience?"
        return {
            **q,
            "id": "follow-" + q["id"],
            "prompt": previous["evaluation"].get("follow_up") or prompt,
            "concepts": [focus],
            "difficulty": difficulty,
            "reason": "Follow-up on a reference concept missing from your previous response.",
        }
    contexts = cfg["contexts"]
    unused = [(idx, c) for idx, c in enumerate(contexts) if f"source-{idx}" not in used]
    source_only = s.type == "Resume-Based" or cfg["source"] in (
        "Resume",
        "Job description",
    )
    base_turns = sum(not h["question"]["id"].startswith("follow-") for h in hist)
    if unused and (source_only or (cfg["source"] == "Combined" and base_turns % 2 == 0)):
        idx, c = unused[0]
        evidence = c["evidence"]
        rubric = s.type if s.type in ("HR", "Behavioral") else "Technical"
        prompt = c["prompt"]
        concepts = [c.get("skill", "design"), "evaluation", "limitation"]
        if rubric == "Behavioral":
            prompt = f"Considering “{evidence}”, describe a relevant situation, your task, what you did and the result."
            concepts = ["task", "action", "result"]
        elif rubric == "HR":
            prompt = f"How does “{evidence}” relate to your preparation for this role? Give a specific example and a learning goal."
            concepts = ["example", "goal", "role"]
        reference = "Connect your own design decision to the cited evidence. Explain one alternative, how you evaluated the choice and a limitation."
        if cfg["mode"] == "MCQ":
            prompt = f"Which approach best supports an interview answer about “{evidence}”?"
            if rubric == "HR":
                reference = "Connect one specific responsibility from this example to the role and identify the skill you still need to develop."
            elif rubric == "Behavioral":
                reference = "Describe the situation, distinguish your own action from the team's work, and identify a result supported by the example."
        return {
            "id": f"source-{idx}",
            "prompt": prompt,
            "category": c.get("skill", c["kind"]),
            "rubric": rubric,
            "concepts": concepts,
            "difficulty": difficulty,
            "reference": reference,
            "reason": "Grounded in your " + c["kind"].lower() + ".",
            "source_evidence": evidence,
            "source_ids": [],
        }
    if source_only and not cfg["question_ids"]:
        return None
    stmt = select(Question)
    if cfg["question_ids"] is not None:
        stmt = stmt.where(Question.id.in_([int(i) for i in cfg["question_ids"] if i.isdigit()]))
    if cfg.get("category"):
        stmt = stmt.where(Question.category == cfg["category"])
    if s.type in ("HR", "Behavioral", "Technical") and cfg["question_ids"] is None:
        stmt = stmt.where(Question.rubric == s.type)
    candidates = [
        q
        for q in session.scalars(stmt)
        if str(q.id) not in used and (cfg["question_ids"] is not None or s.role in q.roles)
    ]
    if not candidates:
        return None
    if s.type == "Mixed" and cfg["question_ids"] is None:
        # Clarifications do not count toward rotation through interview types.
        expected = ("Technical", "Behavioral", "HR")[base_turns % 3]
        candidates = [q for q in candidates if q.rubric == expected] or candidates
    # Nearest available difficulty, then retrieval using concept gaps and question context.
    delta = min(abs(LEVELS.index(q.difficulty) - LEVELS.index(difficulty)) for q in candidates)
    candidates = [
        q for q in candidates if abs(LEVELS.index(q.difficulty) - LEVELS.index(difficulty)) == delta
    ]
    recently_asked = set(cfg.get("prior_ids", []))
    unseen = [q for q in candidates if str(q.id) not in recently_asked]
    candidates = unseen or candidates
    prior = [h["question"]["category"] for h in hist]
    if not gap and prior and len(hist) % 3 == 0:
        candidates = [q for q in candidates if q.category not in prior] or candidates
    search = " ".join(gap or cfg["prior_gaps"] or [s.role])
    if previous and gap:
        search += " " + previous["question"]["category"]
    ranked, method = rank_questions(
        session, search, candidates, allow_semantic=cfg.get("allow_ai", False)
    )
    q = next(q for q in candidates if q.id == ranked[0])
    return {
        **question_dict(q),
        "id": str(q.id),
        "reason": f"{method}. Target difficulty: {difficulty}.",
        "source_ids": [q.id],
        "source_evidence": None,
    }


def next_prompt(session, s):
    base = choose_question(session, s)
    if (
        base
        and s.config.get("allow_ai")
        and s.config["question_ids"] is None
        and not base["id"].startswith("follow-")
    ):
        return StructuredProvider().question(base, s.history, s.role)
    return base


def persist(session):
    try:
        session.commit()
    except StaleDataError:
        session.rollback()
        raise HTTPException(
            409, "The session changed. Reload the current question and try again."
        ) from None


def start_interview(session, user, config: InterviewConfig, commit=True):
    prior = session.scalar(
        select(Interview)
        .where(
            Interview.user_id == user.id,
            Interview.status == "COMPLETED",
            Interview.role == config.role,
        )
        .order_by(Interview.id.desc())
        .limit(1)
    )
    gaps = []
    if prior:
        for h in sorted(prior.history, key=lambda h: h["evaluation"]["score"])[:3]:
            gaps.extend(h["evaluation"]["missing_concepts"][:2])
    s = Interview(
        config=config.model_dump()
        | {
            "contexts": snapshot(session, user.id, config),
            "prior_gaps": gaps,
            "prior_ids": [h["question"]["id"] for h in prior.history] if prior else [],
        },
        status="CREATED",
        user_id=user.id,
        role=config.role,
        type=config.type,
        history=[],
        created_at=now(),
    )
    s.current = next_prompt(session, s)
    if not s.current:
        raise HTTPException(422, "No questions match this configuration.")
    s.current = {**s.current, "asked_at": now().isoformat() + "Z"}
    s.status = "IN_PROGRESS"
    session.add(s)
    if commit:
        persist(session)
    else:
        session.flush()
    return output(s)


def owned(session, user, i):
    s = session.scalar(select(Interview).where(Interview.id == i, Interview.user_id == user.id))
    if not s:
        raise HTTPException(404, "Interview not found.")
    expire(session, s)
    return s


def expire(session, s):
    if s.status == "IN_PROGRESS" and now() >= s.created_at + timedelta(
        minutes=s.config["duration"]
    ):
        s.status = "COMPLETED" if s.history else "ABANDONED"
        s.completed_at = s.created_at + timedelta(minutes=s.config["duration"])
        s.current = None
        persist(session)


@router.get("/questions")
def questions(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(db)],
    q: str = "",
    category: str = "",
    difficulty: str = "",
    role: str = "",
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    stmt = select(Question).order_by(Question.id)
    if category:
        stmt = stmt.where(Question.category == category)
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)
    rows = [r for r in session.scalars(stmt) if not role or role in r.roles]
    if q.strip():
        ranked, _ = rank_questions(session, q[:1000], rows, allow_semantic=False)
        mapping = {r.id: r for r in rows}
        rows = [mapping[i] for i in ranked]
    return [
        question_dict(r) | {"choices": choices(question_dict(r))}
        for r in rows[offset : offset + limit]
    ]


@router.get("/interviews", response_model=list[InterviewView])
def sessions(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(db)],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    rows = list(
        session.scalars(
            select(Interview)
            .where(Interview.user_id == user.id)
            .order_by(Interview.id.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    for s in rows:
        expire(session, s)
    return [output(s) for s in rows]


@router.post("/interviews", response_model=InterviewView, status_code=201)
def start(
    config: InterviewConfig,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(db)],
):
    return start_interview(session, user, config)


@router.get("/interviews/{i}", response_model=InterviewView)
def detail(
    i: int, user: Annotated[User, Depends(current_user)], session: Annotated[Session, Depends(db)]
):
    return output(owned(session, user, i))


@router.post("/interviews/{i}/answers", response_model=InterviewView)
def answer(
    i: int,
    body: AnswerInput,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(db)],
):
    s = owned(session, user, i)
    if s.status != "IN_PROGRESS" or body.question_id != s.current["id"]:
        raise HTTPException(409, "This question is no longer active.")
    q = s.current
    submitted_at = now()
    asked_at = (
        datetime.fromisoformat(q["asked_at"].rstrip("Z")) if q.get("asked_at") else s.created_at
    )
    if s.config["mode"] == "MCQ":
        if body.answer not in choices(q):
            raise HTTPException(422, "Choose one of the listed answers.")
        correct = body.answer == q["reference"]
        score = 100 if correct else 0
        result = {
            "score": score,
            "weights": {"accuracy": 100},
            "dimensions": {"accuracy": score},
            "strengths": ["Correct selection."] if correct else [],
            "weaknesses": [] if correct else ["Review the reference explanation."],
            "suggestions": [],
            "missing_concepts": [] if correct else q["concepts"],
            "model_answer": q["reference"],
            "evidence": [body.answer],
            "confidence": "high",
            "provider": "Multiple choice",
            "gemini_tip": interview_tip(q, correct, body.answer),
            "limitation": None,
            "model": "answer key",
            "rubric_version": "mcq-1",
            "prompt_version": "mcq-1",
            "evaluated_at": submitted_at.isoformat(),
        }
    else:
        result = evaluate(q, body.answer, s.history, allow_ai=s.config.get("allow_ai", False))
    speech = (
        speech_metrics(body.answer, body.duration_seconds)
        if body.duration_seconds and s.config["mode"] == "Voice"
        else None
    )
    s.history = [
        *s.history,
        {
            "question": q,
            "answer": body.answer,
            "evaluation": result,
            "speech": speech,
            "answered_at": submitted_at.isoformat() + "Z",
            "response_seconds": max(0, round((submitted_at - asked_at).total_seconds(), 2)),
        },
    ]
    s.score = round(sum(h["evaluation"]["score"] for h in s.history) / len(s.history), 1)
    s.current = next_prompt(session, s) if len(s.history) < s.config["count"] else None
    if s.current:
        s.current = {**s.current, "asked_at": now().isoformat() + "Z"}
    if not s.current or now() >= s.created_at + timedelta(minutes=s.config["duration"]):
        s.current = None
        s.status = "COMPLETED"
        s.completed_at = now()
    persist(session)
    return output(s)


@router.post("/interviews/{i}/finish", response_model=InterviewView)
def finish(
    i: int, user: Annotated[User, Depends(current_user)], session: Annotated[Session, Depends(db)]
):
    s = owned(session, user, i)
    if s.status == "IN_PROGRESS":
        if not s.history:
            raise HTTPException(
                422, "Answer a question before finishing, or abandon this interview."
            )
        s.status, s.current, s.completed_at = "COMPLETED", None, now()
        persist(session)
    return output(s)


@router.post("/interviews/{i}/abandon", response_model=InterviewView)
def abandon(
    i: int, user: Annotated[User, Depends(current_user)], session: Annotated[Session, Depends(db)]
):
    s = owned(session, user, i)
    if s.status == "IN_PROGRESS":
        s.status, s.current, s.completed_at = "ABANDONED", None, now()
        persist(session)
    return output(s)


@router.get("/interviews/{i}/report")
def report(
    i: int, user: Annotated[User, Depends(current_user)], session: Annotated[Session, Depends(db)]
):
    s = owned(session, user, i)
    lines = [
        f"Student: {user.name}",
        f"{s.role} | {s.type} | {s.created_at:%Y-%m-%d %H:%M} UTC | {s.status}",
        f"Practice score: {s.score}/100" if s.score is not None else "No scored answers.",
        "Automated practice feedback. Local DEMO scores use lexical indicators and require human verification.",
    ]
    for n, h in enumerate(s.history, 1):
        q, e = h["question"], h["evaluation"]
        lines.extend(
            [
                f"Question {n}. {q['prompt']}",
                f"Category: {q['category']} | Difficulty: {q['difficulty']}",
                f"Answer: {h['answer']}",
                f"Score: {e['score']}/100 | {e['provider']} | Evidence confidence: {e['confidence']}",
                f"Rubric {e['rubric_version']} | Prompt {e['prompt_version']} | Model {e['model']}",
                "Dimensions: " + ", ".join(f"{k} {v}/100" for k, v in e["dimensions"].items()),
            ]
        )
        if q.get("source_evidence"):
            lines.append("Source evidence: " + q["source_evidence"])
        for k in (
            "strengths",
            "weaknesses",
            "suggestions",
            "missing_concepts",
            "evidence",
        ):
            if e[k]:
                lines.append(k.replace("_", " ").capitalize() + ": " + "; ".join(e[k]))
        lines.append("Reference explanation: " + e["model_answer"])
    return pdf_report("Interview practice report", lines)


@router.post("/voice")
def transcribe(
    file: Annotated[UploadFile, File()],
    duration_seconds: Annotated[float, Form(ge=0.001, le=7200)],
    user: Annotated[User, Depends(current_user)],
):
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(503, "Transcription unavailable. Enter your answer as text.")
    formats = {
        "audio/webm": "webm",
        "video/webm": "webm",
        "audio/ogg": "ogg",
        "audio/mp4": "mp4",
        "audio/mpeg": "mp3",
        "audio/wav": "wav",
        "audio/x-wav": "wav",
        "audio/x-m4a": "m4a",
    }
    mime = (file.content_type or "").split(";")[0]
    if mime not in formats:
        raise HTTPException(415, "Unsupported recording format.")
    content = file.file.read(20 * 1024 * 1024 + 1)
    if not content or len(content) > 20 * 1024 * 1024:
        raise HTTPException(413, "Upload a recording between one byte and 20 MB.")
    valid = {
        "webm": content.startswith(bytes.fromhex("1a45dfa3")),
        "wav": content.startswith(b"RIFF") and content[8:12] == b"WAVE",
        "mp4": content[4:8] == b"ftyp",
        "m4a": content[4:8] == b"ftyp",
        "ogg": content.startswith(b"OggS"),
        "mp3": content.startswith(b"ID3")
        or content[0] == 255
        and len(content) > 1
        and content[1] & 224 == 224,
    }
    if not valid[formats[mime]]:
        raise HTTPException(415, "Audio signature does not match the declared format.")
    try:
        from openai import OpenAI

        result = OpenAI(timeout=55, max_retries=0).audio.transcriptions.create(
            model=os.getenv("OPENAI_TRANSCRIPTION_MODEL", "gpt-4o-mini-transcribe"),
            file=("answer." + formats[mime], content, mime),
        )
        transcript = result.text.strip()
        if not transcript:
            raise ValueError("No speech")
    except (OpenAIError, ValueError, TypeError, AttributeError, IndexError):
        raise HTTPException(
            503,
            "Transcription unavailable. Replay the recording or enter your answer as text.",
        ) from None
    return {
        "transcript": transcript,
        "speech": speech_metrics(transcript, duration_seconds),
    }
