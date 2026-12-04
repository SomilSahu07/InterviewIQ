import io
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import openai
import pytest
from bank import curated
from core import Base, User, now
from fastapi import HTTPException, UploadFile
from interview_evaluation import RUBRICS, Dimension, Feedback, evaluate, speech_metrics, weighted
from interviews import (
    AnswerInput,
    Interview,
    InterviewConfig,
    answer,
    owned,
    report,
    start_interview,
    target_difficulty,
    transcribe,
)
from retrieval import Question, lexical_rank, rrf, seed_bank
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from starlette.datastructures import Headers


@pytest.fixture
def practice_db(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as s:
        u = User(name="Student", email="student@example.test", password_hash="test-only")
        s.add(u)
        seed_bank(s)
        yield s, u
    engine.dispose()


def test_bank_seed_is_unique_and_retains_edits(practice_db):
    s, _ = practice_db
    rows = list(s.scalars(select(Question)))
    assert len(rows) >= 60 and len({r.category for r in rows}) >= 15
    assert len(rows) == len({r.prompt for r in rows})
    s.delete(rows[0])
    s.commit()
    seed_bank(s)
    assert s.get(Question, rows[0].id) is None


def test_adaptive_state_history_and_pdf(practice_db):
    s, u = practice_db
    state = start_interview(s, u, InterviewConfig(count=2, difficulty="Intermediate"))
    assert state["status"] == "IN_PROGRESS" and "reference" not in state["current"]
    body = AnswerInput(question_id=state["current"]["id"], answer="I am unsure.")
    next_ = answer(state["id"], body, u, s)
    assert next_["current"]["id"].startswith("follow-")
    assert next_["current"]["difficulty"] == "Beginner"
    assert body.answer.rstrip(".") in next_["current"]["prompt"]
    with pytest.raises(HTTPException) as exc:
        answer(state["id"], body, u, s)
    assert exc.value.status_code == 409
    final = answer(
        state["id"],
        AnswerInput(question_id=next_["current"]["id"], answer="I would check a concrete example."),
        u,
        s,
    )
    assert final["status"] == "COMPLETED" and final["current"] is None
    assert len(final["history"]) == 2 and final["score"] >= 0
    assert report(state["id"], u, s).body.startswith(b"%PDF")


def test_fixed_set_and_deadline(practice_db):
    s, u = practice_db
    state = start_interview(s, u, InterviewConfig(question_ids=["2", "3"], count=2), commit=False)
    s.commit()
    first = state["current"]["id"]
    next_ = answer(state["id"], AnswerInput(question_id=first, answer="Unsure"), u, s)
    assert {first, next_["current"]["id"]} == {"2", "3"}
    row = s.get(Interview, state["id"])
    row.created_at = now() - timedelta(days=1)
    s.commit()
    assert owned(s, u, row.id).status == "COMPLETED"
    with pytest.raises(HTTPException) as e:
        owned(s, SimpleNamespace(id=-1), row.id)
    assert e.value.status_code == 404


@pytest.mark.parametrize(
    "level,score,expected",
    [
        ("Advanced", 99, "Advanced"),
        ("Beginner", 80, "Intermediate"),
        ("Advanced", 27, "Intermediate"),
        ("Beginner", 40, "Beginner"),
    ],
)
def test_bounds(level, score, expected):
    assert (
        target_difficulty(
            level, {"question": {"difficulty": level}, "evaluation": {"score": score}}
        )
        == expected
    )


def test_score_rejects_wrong_schema():
    assert weighted({"a": 80, "b": 60}, {"a": 75, "b": 25}) == 75
    with pytest.raises(ValueError):
        weighted({"a": 120}, {"a": 100})
    with pytest.raises(ValueError):
        weighted({"other": 50}, {"a": 100})


def test_provider_validation_and_local_fallback(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    client = MagicMock()
    monkeypatch.setattr(openai, "OpenAI", lambda **kwargs: client)
    q = curated()[0]
    text = "They refer to the same list."
    parsed = Feedback(
        dimensions=[Dimension(name=n, score=74) for n in RUBRICS["Technical"]],
        strengths=["Explains shared reference"],
        weaknesses=[],
        missing_concepts=[],
        suggestions=["Describe copying."],
        model_answer=q["reference"],
        evidence=[text],
        confidence="moderate",
    )
    reply = SimpleNamespace(output_parsed=parsed, status="completed", model="mock-structured")
    client.responses.parse.return_value = reply
    assert evaluate(q, text)["provider"].startswith("DEMO")
    client.responses.parse.assert_not_called()
    assert evaluate(q, text, allow_ai=True)["score"] == 74
    parsed.evidence = ["fabricated quotation"]
    invalid = evaluate(q, text, allow_ai=True)
    assert invalid["provider"].startswith("DEMO") and invalid["evidence"] == [text]
    reply.output_parsed = None
    assert evaluate(q, text, allow_ai=True)["confidence"] == "low"


def test_speech_timing_and_transcription(monkeypatch):
    transcript = "Um, I tested the index. Actually I tested the query."
    stats = speech_metrics(transcript, 12)
    assert (
        stats["approximate_wpm"] == 50
        and stats["fillers"]["um"] == 1
        and stats["pause_frequency"] is None
    )
    audio = UploadFile(
        io.BytesIO(bytes.fromhex("1a45dfa3") + b"synthetic recording"),
        filename="sample.webm",
        headers=Headers({"content-type": "audio/webm"}),
    )
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(HTTPException) as e:
        transcribe(audio, 12, SimpleNamespace())
    assert e.value.status_code == 503
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    client = MagicMock()
    client.audio.transcriptions.create.return_value = SimpleNamespace(text=transcript)
    monkeypatch.setattr(openai, "OpenAI", lambda **kwargs: client)
    result = transcribe(audio, 12, SimpleNamespace())
    assert result["speech"] == stats and result["transcript"] == transcript


def test_retrieval_baseline_and_rank_fusion():
    assert lexical_rank("binary search", {1: "query plan", 2: "sorted binary search"})[0] == 2
    assert rrf([[1, 2, 3], [2, 3, 4]])[0] == 2


def test_grounded_question_and_plan_validation():
    from provider import ActivityWording, GroundedQuestion, StructuredProvider, StudyPlan

    client = MagicMock()
    provider = StructuredProvider(client)
    base = curated()[0] | {"reason": "Local TF-IDF", "source_ids": [1]}

    def reply(obj):
        client.responses.parse.return_value = SimpleNamespace(status="completed", output_parsed=obj)

    reply(
        GroundedQuestion(
            question="What would change with a shallow copy?", source_excerpt="shallow copy"
        )
    )
    variant = provider.question(base, [], "Software Engineer")
    assert variant["source_ids"] == [1] and variant["prompt"] != "Local TF-IDF"
    assert variant["grounding_excerpt"] == "shallow copy"
    reply(
        GroundedQuestion(question="Did you deploy this on Kubernetes?", source_excerpt="Kubernetes")
    )
    assert provider.question(base, [], "Software Engineer")["prompt"] == base["prompt"]
    items = [
        {
            "id": "A",
            "topic": "Python",
            "activity": "Practice explaining Python references.",
            "minutes": 20,
            "priority": "High",
        }
    ]
    reply(StudyPlan(activities=[ActivityWording(id="wrong", instruction="Speak about Python.")]))
    assert provider.roadmap(items)["items"] == items
    reply(
        StudyPlan(
            activities=[
                ActivityWording(id="A", instruction="Use Python to illustrate a shared reference.")
            ]
        )
    )
    phrased = provider.roadmap(items)["items"][0]
    assert phrased["activity"] != items[0]["activity"] and phrased["priority"] == "High"
