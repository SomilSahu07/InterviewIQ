import base64
import io
import json
from unittest.mock import MagicMock

import httpx
import pymupdf
import pytest
import resume_nlp
from coding_practice import PROBLEMS, catalog, judge, review_code
from docx import Document
from practice_storage import remove, save
from resume_nlp import analyze_resume, extract_document, match_job


def test_document_evidence_and_job_weights():
    resume = analyze_resume(
        "Education\nB.Tech\nProjects\nWorked on a Python tool processing 200 records\nSkills\nPostgres"
    )
    result = match_job("Required: Python and SQL\nPreferred: JavaScript", resume)
    assert result["score"] == 60
    assert [r["status"] for r in result["requirements"]] == [
        "exact",
        "partial",
        "missing",
    ]
    assert result["requirements"][1]["evidence"] == "Postgres"
    assert (
        resume["outcomes"]
        == resume["weak_bullets"]
        == ["Worked on a Python tool processing 200 records"]
    )
    assert resume["questions"] and all(q["source"] for q in resume["questions"])
    assert match_job("Coach the student debating club", resume)["score"] is None


def test_semantic_threshold_requires_concrete_evidence(monkeypatch):
    monkeypatch.setattr(resume_nlp, "embed_lines", lambda lines: [[1, 0], [0.9, 0.1]])
    result = match_job(
        "Required: SQL", analyze_resume("Projects\nDeveloped relational queries"), True
    )
    assert result["score"] == 50
    assert result["requirements"][0]["evidence"] == "Developed relational queries"
    monkeypatch.setattr(resume_nlp, "embed_lines", lambda lines: [[1, 0], [0, 1]])
    assert (
        match_job("Required: SQL", analyze_resume("Projects\nDesigned art posters"), True)["score"]
        == 0
    )


def test_parse_real_document_formats_and_reject_scans():
    doc = Document()
    doc.add_paragraph("Projects: Python data pipeline")
    handle = io.BytesIO()
    doc.save(handle)
    assert extract_document("resume.docx", handle.getvalue()) == "Projects: Python data pipeline"
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        with pytest.raises(ValueError, match="OCR"):
            extract_document("resume.pdf", pdf.tobytes())
        page.insert_text((20, 30), "Projects: Python data pipeline")
        assert "Python" in extract_document("resume.pdf", pdf.tobytes())
    with pytest.raises(ValueError):
        extract_document("bad.docx", b"PKbroken")
    with pytest.raises(ValueError):
        extract_document("disguised.pdf", b"not a pdf")


def test_local_storage_uses_private_random_key(tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    key = save(b"private")
    path = tmp_path / key.split("/")[1]
    assert path.read_bytes() == b"private" and path.stat().st_mode & 0o777 == 0o600
    remove(key)
    remove(key)
    assert not path.exists()


def test_azure_storage_adapter(monkeypatch):
    import practice_storage

    provider = MagicMock()
    monkeypatch.setattr(practice_storage, "blob", lambda key: provider)
    monkeypatch.setenv("STORAGE_BACKEND", "azure")
    key = save(b"private")
    assert key.startswith("azure/")
    provider.upload_blob.assert_called_once_with(b"private", overwrite=False)
    remove(key)
    provider.delete_blob.assert_called_once_with(delete_snapshots="include")


def test_sandbox_adapter_enforces_limits_and_honors_compilation_errors(monkeypatch):
    monkeypatch.setenv("JUDGE0_URL", "http://runner.invalid")

    def respond(req):
        if req.method == "POST":
            payload = json.loads(req.content)
            assert payload["enable_network"] is False and payload["cpu_time_limit"] == 2
            assert base64.b64decode(payload["source_code"]) == b"student"
            return httpx.Response(201, json={"token": "token"})
        return httpx.Response(
            200,
            json={
                "status": {"id": 6, "description": "Compilation Error"},
                "compile_output": base64.b64encode(b"Compiler diagnostic").decode(),
            },
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        status, results = judge(PROBLEMS["first-signal"], "python", "student", client)
    assert status == "COMPILE_ERROR" and results[0]["passed"] is False
    assert results[0]["diagnostics"] == "Compiler diagnostic"


def test_runner_absent_or_error_cannot_pass(monkeypatch):
    monkeypatch.delenv("JUDGE0_URL", raising=False)
    p = PROBLEMS["revision-streak"]
    assert judge(p, "python", "student") == ("UNAVAILABLE", [])
    assert catalog("revision")[0]["execution_available"] is False
    monkeypatch.setenv("JUDGE0_URL", "http://runner.invalid")
    with httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(503))) as client:
        assert judge(p, "python", "student", client) == ("UNAVAILABLE", [])


def test_ai_extraction_only_accepts_source_quotes(monkeypatch):
    import openai

    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    fake = MagicMock()
    monkeypatch.setattr(openai, "OpenAI", lambda **kw: fake)
    fake.responses.parse.return_value.output_parsed = resume_nlp.ResumeSections(
        excerpts=[
            resume_nlp.SectionExcerpt(section="education", excerpt="Bachelor of science"),
            resume_nlp.SectionExcerpt(section="education", excerpt="Invented qualification"),
        ]
    )
    resume = analyze_resume("Bachelor of science", True)
    assert resume["sections"]["education"] == ["Bachelor of science"]
    assert fake.responses.parse.call_args.kwargs["store"] is False
    fake.responses.parse.return_value.output_parsed = None
    assert review_code(PROBLEMS["first-signal"], "student", True)["provider"].startswith(
        "UNAVAILABLE"
    )


def test_private_upload_match_and_reports(tmp_path, monkeypatch):
    import practice
    from core import Base, User, current_user, db
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    engine = create_engine(f"sqlite:///{tmp_path / 'practice.sqlite'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                User(
                    name=f"Student {i}",
                    email=f"student{i}@example.test",
                    password_hash="unused",
                )
                for i in (1, 2)
            ]
        )
        session.commit()

    def database():
        with Session(engine) as conn:
            yield conn

    owner = User(id=1)
    app = FastAPI(telemetry={"tracing": False, "metrics": False, "logs": False})
    app.include_router(practice.router, prefix="/api")
    app.dependency_overrides[db] = database
    app.dependency_overrides[current_user] = lambda: owner
    with TestClient(app) as api:
        buffer = io.BytesIO()
        doc = Document()
        for line in (
            "Education",
            "B.Tech",
            "Projects",
            "Developed a Python classifier with sklearn",
        ):
            doc.add_paragraph(line)
        doc.save(buffer)
        upload = api.post("/api/resumes", files={"file": ("resume.docx", buffer.getvalue())})
        assert upload.status_code == 201
        resume = upload.json()
        assert resume["analysis"]["completeness"] == 60
        assert (
            api.post(
                "/api/jobs",
                json={
                    "description": "Required: Python and ML",
                    "resume_id": resume["id"],
                },
            ).json()["analysis"]["score"]
            == 75
        )
        report = api.get(f"/api/resumes/{resume['id']}/report")
        assert report.headers["content-type"] == "application/pdf"
        with pymupdf.open(stream=report.content, filetype="pdf") as pdf:
            assert "Developed a Python classifier" in pdf[0].get_text()
        monkeypatch.setattr(practice, "runner_url", lambda: "http://runner.invalid")
        monkeypatch.setattr(
            practice,
            "judge",
            lambda *args: (
                "PASSED",
                [
                    {
                        "case": 1,
                        "status": "Accepted",
                        "passed": True,
                        "time_seconds": "0.02",
                        "memory_kb": 600,
                    }
                ],
            ),
        )
        submitted = api.post(
            "/api/coding/submissions",
            json={
                "problem_id": "first-signal",
                "language": "python",
                "code": "# synthetic fixture",
            },
        )
        assert submitted.status_code == 201
        sub = submitted.json()["id"]
        with pymupdf.open(
            stream=api.get(f"/api/coding/submissions/{sub}/report").content,
            filetype="pdf",
        ) as pdf:
            assert "Accepted" in pdf[0].get_text()
        owner.id = 2
        for path in ["resumes", "jobs", "coding/submissions"]:
            assert api.get("/api/" + path).json() == []
        assert api.get(f"/api/resumes/{resume['id']}/report").status_code == 404
        assert api.get(f"/api/coding/submissions/{sub}/report").status_code == 404
        assert (
            api.post(
                "/api/jobs",
                json={"description": "Required: Java", "resume_id": resume["id"]},
            ).status_code
            == 404
        )
    engine.dispose()


def test_project_prompts_and_writing_feedback_are_grounded():
    evidence = "Built a chatbot chatbot that calls a API."
    analysis = analyze_resume("Projects\n" + evidence)
    topics = {q["topic"] for q in analysis["questions"] if q.get("topic")}
    assert topics == {
        "Architecture",
        "Model selection",
        "Dataset",
        "Evaluation",
        "Deployment",
        "Scalability",
        "Limitations",
    }
    assert all(q["source"] == evidence for q in analysis["questions"])
    assert len(analysis["grammar_feedback"]) == 2
