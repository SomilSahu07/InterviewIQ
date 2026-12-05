"""Exercise public HTTP entry points across the login, student and faculty flows."""

import os
import re
import secrets
from datetime import UTC, datetime, timedelta

import main
import pytest
from core import Base, User, db
from fastapi.testclient import TestClient
from retrieval import seed_bank
from sqlalchemy import create_engine


@pytest.fixture()
def platform(tmp_path, monkeypatch):
    engine = create_engine(os.getenv("IQ_TEST_DATABASE_URL", f"sqlite:///{tmp_path}/platform.db"))
    Base.metadata.create_all(engine)
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(engine, expire_on_commit=False)

    def scoped():
        with factory() as s:
            yield s

    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setenv("MAIL_DIR", str(tmp_path / "mail"))
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    main.app.dependency_overrides[db] = scoped
    with factory() as s:
        seed_bank(s)
    try:
        yield TestClient(main.app), factory, tmp_path
    finally:
        main.app.dependency_overrides.pop(db)
        engine.dispose()


def signup(c, name):
    email = f"{name.lower()}-{secrets.token_hex(4)}@example.org"
    r = c.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "testing-example-passphrase"},
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_roles_assignments_and_roadmap(platform):
    c, factory, _ = platform
    student = signup(c, "Learner")
    assert c.get("/api/admin").status_code == 403
    assert c.get("/api/dashboard").json()["readiness"] is None
    admin = signup(c, "Operator")
    teacher = signup(c, "Teacher")
    other = signup(c, "Visitor")
    with factory() as s:
        for uid, role in [
            (admin["id"], "ADMIN"),
            (teacher["id"], "FACULTY"),
            (other["id"], "FACULTY"),
        ]:
            s.get(User, uid).role = role
        s.commit()

    def login(u):
        assert (
            c.post(
                "/api/auth/login",
                json={"email": u["email"], "password": "testing-example-passphrase"},
            ).status_code
            == 200
        )

    login(admin)
    cohort = c.post(
        "/api/admin/cohorts",
        json={"faculty_id": teacher["id"], "student_ids": [student["id"]], "name": "Test section"},
    )
    assert cohort.status_code == 201, cohort.text
    login(teacher)
    a = c.post(
        "/api/faculty/assignments",
        json={
            "cohort_id": cohort.json()["id"],
            "title": "Python fundamentals",
            "category": "Python",
            "difficulty": "Beginner",
            "deadline": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
        },
    )
    assert a.status_code == 201, a.text
    aid = a.json()["id"]
    login(other)
    assert c.get(f"/api/faculty/export/{aid}").status_code == 404
    login(student)
    start = c.post(f"/api/assignments/{aid}/start")
    assert start.status_code == 200, start.text
    interview = start.json()
    iid = interview["id"]
    assert c.post(f"/api/assignments/{aid}/start").json()["id"] == iid
    for _ in range(interview["count"]):
        reply = c.post(
            f"/api/interviews/{iid}/answers",
            json={
                "question_id": interview["current"]["id"],
                "answer": "I need more practice with this.",
            },
        )
        assert reply.status_code == 200, reply.text
        interview = reply.json()
    assert interview["status"] == "COMPLETED"
    dashboard = c.get("/api/dashboard").json()
    assert dashboard["completed_interviews"] == 1 and dashboard["readiness"] is not None
    assert dashboard["assignments"][0]["completed"]
    plan = c.get("/api/roadmap?days=30").json()["items"]
    assert len(plan) == 30
    assert c.patch("/api/roadmap/" + plan[0]["id"], json={"completed": True}).status_code == 200
    assert c.get("/api/roadmap?days=30").json()["items"][0]["completed"]
    assert c.get(f"/api/interviews/{iid}/report").content.startswith(b"%PDF")
    login(teacher)
    result = c.get("/api/faculty").json()["assignments"][0]
    assert result["average"] == interview["score"]
    assert c.get(f"/api/interviews/{iid}").status_code == 404
    assert "Learner" in c.get(f"/api/faculty/export/{aid}").text


def test_account_lifecycle(platform):
    c, factory, root = platform
    user = signup(c, "Account")
    assert (
        c.patch("/api/profile", json={"name": "Edited", "target_role": "Python Developer"}).json()[
            "name"
        ]
        == "Edited"
    )
    assert c.post("/api/auth/forgot", json={"email": user["email"]}).status_code == 200
    raw = re.search(
        r"\n([A-Za-z0-9_-]{54})\s*$", next((root / "mail").glob("*.eml")).read_text()
    ).group(1)
    password = "replacement-long-passphrase"
    reset = {"token": raw, "password": password}
    assert c.post("/api/auth/reset", json=reset).status_code == 200
    assert c.post("/api/auth/reset", json=reset).status_code == 400
    assert c.get("/api/profile").status_code == 401
    assert (
        c.post("/api/auth/login", json={"email": user["email"], "password": password}).status_code
        == 200
    )
    assert (
        c.post("/api/auth/logout", headers={"Origin": "https://outside.example"}).status_code == 403
    )
    assert c.request("DELETE", "/api/profile", json={"password": password}).status_code == 200
    assert c.get("/api/profile").status_code == 401
    with factory() as s:
        assert s.get(User, user["id"]) is None


def test_invalid_password_private(platform):
    c, _, _ = platform
    res = c.post(
        "/api/auth/register", json={"name": "A", "email": "a@example.org", "password": "secret"}
    )
    assert res.status_code == 422 and "secret" not in res.text


def test_upload_budget_and_replay(platform, monkeypatch):
    import io

    from docx import Document

    c, _, root = platform
    monkeypatch.setenv("UPLOAD_DIR", str(root / "files"))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    signup(c, "Uploader")
    document = Document()
    document.add_paragraph("Skills: Python and SQL")
    stream = io.BytesIO()
    document.save(stream)
    upload = {"file": ("test.docx", stream.getvalue(), "application/octet-stream")}
    headers = {"Idempotency-Key": "first-upload"}
    endpoint = "/api/v1/resumes"
    a = c.post(endpoint, files=upload, headers=headers)
    assert a.status_code == 201
    assert c.post(endpoint, files=upload, headers=headers).json()["id"] == a.json()["id"]
    assert (
        c.post(endpoint, files=upload, headers=headers, data={"ai_assist": "true"}).status_code
        == 409
    )
    assert c.post(endpoint, content=b"x" * (6 * 1024**2 + 1)).status_code == 413
    assert (
        c.post(
            endpoint, files={"file": ("test.docx", stream.getvalue(), "application/pdf")}
        ).status_code
        == 422
    )
    assert c.get(endpoint + "?limit=1&offset=1").json() == []
    assert c.delete(endpoint + "/" + str(a.json()["id"])).status_code == 200
    assert not list((root / "files").iterdir())


def test_postgresql_hybrid_retrieval(platform, monkeypatch):
    import retrieval
    from sqlalchemy import select

    _, factory, _ = platform
    with factory() as s:
        if s.bind.dialect.name != "postgresql":
            pytest.skip("pgvector test requires PostgreSQL")
        rows = list(s.scalars(select(retrieval.Question).order_by(retrieval.Question.id).limit(3)))
        monkeypatch.setenv("OPENAI_API_KEY", "mock")
        monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "synthetic")
        for idx, q in enumerate(rows):
            q.embedding_model = "synthetic"
            q.embedding = [int(j == idx) for j in range(1536)]
        monkeypatch.setattr(retrieval, "embed", lambda texts: [rows[0].embedding])
        s.flush()
        ranked, method = retrieval.rank_questions(s, rows[0].concepts[0], rows)
        assert "pgvector" in method and ranked[0] == rows[0].id
        s.rollback()


def test_gemini_practice_invitation_consent_and_fallback(platform, monkeypatch):
    import gemini_practice as practice
    import httpx

    client, _, _ = platform
    path = "/api/v1/practice/python-grid"
    assert client.get(path).json()["criteria"]
    body = dict(
        answer="All rows share one list.", invitation="wrong", adult_in_india=True, consent=True
    )
    assert client.post(path + "/feedback", json=body).status_code == 401
    user = signup(client, "Invited")
    monkeypatch.setenv("GEMINI_INVITE_SECRET", "test-signing-secret")
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder")
    assert client.post(path + "/feedback", json=body).status_code == 403
    body["invitation"] = practice.invite_for(user["email"], "test-signing-secret")
    for field in ("adult_in_india", "consent"):
        assert client.post(path + "/feedback", json={**body, field: False}).status_code == 403

    def provider(url, *, headers, json, timeout):
        payload = str(json)
        assert body["answer"] in payload and user["email"] not in payload
        assert body["invitation"] not in payload
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {"parts": [{"text": "Explain why each row changes."}]},
                    }
                ]
            },
        )

    monkeypatch.setattr(practice.httpx, "post", provider)
    assert client.post(path + "/feedback", json=body).json()["provider"] == "Google Gemini"
    monkeypatch.delenv("GEMINI_API_KEY")
    assert client.post(path + "/feedback", json=body).json()["provider"] == "Local self-review"
