import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from coding_practice import PROBLEMS, catalog, judge, review_code, runner_url
from core import Base, User, current_user, db, pdf_report
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile
from practice_storage import remove, save
from pydantic import BaseModel, Field
from replays import claim, save_claim
from resume_nlp import MAX_UPLOAD, analyze_resume, extract_document, match_job
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column
from views import JobView, ResumeView, SubmissionView
from workspace_coaching import job_tip, resume_tip

router = APIRouter(prefix="", tags=["Practice"])


CurrentUser = Annotated[User, Depends(current_user)]
Database = Annotated[Session, Depends(db)]


class OwnedRecord:
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class Resume(OwnedRecord, Base):
    __tablename__ = "resumes"
    filename: Mapped[str] = mapped_column(String(180))
    storage_key: Mapped[str] = mapped_column(String(64))
    analysis: Mapped[dict] = mapped_column(JSON)


class JobMatch(OwnedRecord, Base):
    __tablename__ = "job_matches"
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text)
    analysis: Mapped[dict] = mapped_column(JSON)


class Submission(OwnedRecord, Base):
    __tablename__ = "coding_submissions"
    problem_id: Mapped[str] = mapped_column(String(80))
    language: Mapped[str] = mapped_column(String(12))
    code: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32))
    results: Mapped[list] = mapped_column(JSON)
    review: Mapped[dict] = mapped_column(JSON)


class JobInput(BaseModel):
    description: str = Field(min_length=8, max_length=64000)
    resume_id: int
    title: str = Field(default="", max_length=180)
    semantic: bool = False


class CodeInput(BaseModel):
    problem_id: str
    language: Literal["python", "java", "cpp"]
    code: str = Field(min_length=1, max_length=32768)
    ai_review: bool = False


def own(session, model, user_id, record_id):
    record = session.scalar(select(model).where(model.id == record_id, model.user_id == user_id))
    if record is None:
        raise HTTPException(404, "Record not found.")
    return record


def serialize(obj):
    fields = (
        "id",
        "created_at",
        "filename",
        "title",
        "resume_id",
        "analysis",
        "problem_id",
        "language",
        "status",
        "results",
        "review",
        "code",
    )
    return {f: getattr(obj, f) for f in fields if hasattr(obj, f)}


def history(session, model, user_id, limit=50, offset=0):
    return [
        serialize(row)
        for row in session.scalars(
            select(model)
            .where(model.user_id == user_id)
            .order_by(model.id.desc())
            .limit(limit)
            .offset(offset)
        )
    ]


def ingest(file, allow_text=False):
    filename = Path((file.filename or "").replace("\\", "/")).name[:180]
    allowed = {
        ".pdf": {"application/pdf"},
        ".docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
        ".txt": {"text/plain"},
    }
    declared = (file.content_type or "").lower().split(";")[0]
    if declared not in {"", "application/octet-stream"} and declared not in allowed.get(
        Path(filename).suffix.lower(), set()
    ):
        raise HTTPException(422, "File type does not match its extension.")
    data = file.file.read(MAX_UPLOAD + 1)
    try:
        return filename, data, extract_document(filename, data, allow_text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def purge_files(session, user_id):
    for key in session.scalars(select(Resume.storage_key).where(Resume.user_id == user_id)):
        remove(key)


@router.post("/resumes", response_model=ResumeView, status_code=201)
def upload_resume(
    *,
    file: Annotated[UploadFile, File()],
    ai_assist: bool = Form(False),
    user: CurrentUser,
    session: Database,
    idempotency_key: str | None = Header(None, max_length=128),
):
    filename, data, text = ingest(file)
    entry, previous = claim(
        session,
        user.id,
        Resume,
        idempotency_key,
        filename + str(ai_assist) + hashlib.sha256(data).hexdigest(),
    )
    if previous:
        return serialize(previous)
    analysis = analyze_resume(text)
    analysis["gemini_tip"] = resume_tip(analysis)
    try:
        key = save(data)
    except Exception as exc:
        raise HTTPException(503, "Private file storage is unavailable.") from exc
    record = Resume(user_id=user.id, filename=filename, storage_key=key, analysis=analysis)
    try:
        save_claim(session, record, entry)
    except Exception:
        session.rollback()
        remove(key)
        raise
    return serialize(record)


@router.get("/resumes", response_model=list[ResumeView])
def resumes(
    user: CurrentUser,
    session: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return history(session, Resume, user.id, limit, offset)


@router.get("/resumes/{record_id}/report")
def resume_report(record_id: int, user: CurrentUser, session: Database):
    record = own(session, Resume, user.id, record_id)
    a = record.analysis
    return pdf_report(
        "Resume analysis",
        [
            record.filename,
            f"Uploaded {record.created_at.date()} · version {record.id}",
            a["provider"],
            f"Completeness {a['completeness']} / 100",
            a["formula"],
            "Skill evidence",
            *[f"{s['skill']} | {s['evidence']}" for s in a["skills"]],
            "Recommendations",
            *a["suggestions"],
            *([f"Gemini coaching · {a['gemini_tip']}"] if a.get("gemini_tip") else []),
            "Weak bullet evidence",
            *a["weak_bullets"],
            "Practice questions",
            *[f"{q['question']} Source: {q['source']}" for q in a["questions"]],
        ],
    )


def create_match(payload, session, user, key=None):
    entry, previous = claim(session, user.id, JobMatch, key, payload.model_dump_json())
    if previous:
        return serialize(previous)
    record = own(session, Resume, user.id, payload.resume_id)
    description = payload.description.strip()
    if len(description) < 8:
        raise HTTPException(422, "Provide a job description with at least eight characters.")
    title = payload.title.strip() or description.splitlines()[0][:100]
    analysis = match_job(description, record.analysis)
    analysis["gemini_tip"] = job_tip(analysis)
    job = JobMatch(
        user_id=user.id,
        resume_id=record.id,
        description=description,
        title=title,
        analysis=analysis,
    )
    save_claim(session, job, entry)
    return serialize(job)


@router.post("/jobs", response_model=JobView, status_code=201)
def job(
    payload: JobInput,
    user: CurrentUser,
    session: Database,
    idempotency_key: str | None = Header(None, max_length=128),
):
    return create_match(payload, session, user, idempotency_key)


@router.post("/jobs/upload", response_model=JobView, status_code=201)
def upload_job(
    *,
    file: Annotated[UploadFile, File()],
    resume_id: Annotated[int, Form()],
    title: str = Form("", max_length=180),
    semantic: bool = Form(False),
    user: CurrentUser,
    session: Database,
    idempotency_key: str | None = Header(None, max_length=128),
):
    _, _, description = ingest(file, allow_text=True)
    return create_match(
        JobInput(resume_id=resume_id, title=title, description=description, semantic=semantic),
        session,
        user,
        idempotency_key,
    )


@router.get("/jobs", response_model=list[JobView])
def jobs(
    user: CurrentUser,
    session: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return history(session, JobMatch, user.id, limit, offset)


@router.get("/coding/problems")
def problems(
    *,
    q: str = Query("", max_length=160),
    difficulty: str = "",
    user: CurrentUser,
):
    return catalog(q, difficulty)


@router.post("/coding/submissions", response_model=SubmissionView, status_code=201)
def submit(
    payload: CodeInput,
    user: CurrentUser,
    session: Database,
    idempotency_key: str | None = Header(None, max_length=128),
):
    problem = PROBLEMS.get(payload.problem_id)
    if not problem:
        raise HTTPException(404, "Problem not found.")
    entry, previous = claim(
        session, user.id, Submission, idempotency_key, payload.model_dump_json()
    )
    if previous:
        return serialize(previous)
    if not runner_url():
        raise HTTPException(
            503,
            "Execution unavailable. Configure a dedicated sandboxed Judge0 service.",
        )
    status, results = judge(problem, payload.language, payload.code)
    review = review_code(problem, payload.code, payload.ai_review)
    attempt = Submission(
        user_id=user.id,
        problem_id=payload.problem_id,
        language=payload.language,
        code=payload.code,
        status=status,
        results=results,
        review=review,
    )
    save_claim(session, attempt, entry)
    return serialize(attempt)


@router.get("/coding/submissions", response_model=list[SubmissionView])
def submissions(
    user: CurrentUser,
    session: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return history(session, Submission, user.id, limit, offset)


@router.get("/coding/submissions/{record_id}/report")
def coding_report(record_id: int, user: CurrentUser, session: Database):
    record = own(session, Submission, user.id, record_id)
    return pdf_report(
        "Coding assessment",
        [
            PROBLEMS[record.problem_id]["title"],
            record.created_at.isoformat(),
            f"Language: {record.language}",
            f"Execution: {record.status}",
            *[
                f"Case {r['case']}: {r['status']} | seconds: {r['time_seconds']} | KiB: {r['memory_kb']}"
                for r in record.results
            ],
            *[f"{k}: {v}" for k, v in record.review.items()],
            "Submitted source",
            *record.code.splitlines(),
        ],
    )


@router.delete("/resumes/{record_id}")
def delete_resume(record_id: int, user: CurrentUser, session: Database):
    record = own(session, Resume, user.id, record_id)
    remove(record.storage_key)
    session.delete(record)
    session.commit()
    return {"deleted": True}


@router.get("/jobs/{record_id}/report")
def job_report(record_id: int, user: CurrentUser, session: Database):
    job = own(session, JobMatch, user.id, record_id)
    a = job.analysis
    lines = [
        job.title,
        f"Resume version {job.resume_id} · {job.created_at.date()}",
        f"Document coverage: {a['score']}%"
        if a["score"] is not None
        else "No recognized requirements",
        a["formula"],
        a["semantic_provider"],
        "Requirement evidence",
    ]
    for r in a["requirements"]:
        lines.extend([f"{r['skill']} ({r['importance']}) · {r['status']}", r["reason"]])
        if r["evidence"]:
            lines.append(r["evidence"])
    return pdf_report("Job comparison", lines + ["Recommendations", *a["suggestions"]])
