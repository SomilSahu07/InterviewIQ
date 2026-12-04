import hashlib
import io
import os
import re
from datetime import UTC, datetime
from xml.sax.saxutils import escape

from fastapi import Depends, HTTPException, Request, Response
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./interviewiq.db")
PRODUCTION = os.getenv("APP_ENV") == "production"
engine = create_engine(DATABASE_URL, pool_pre_ping=True, hide_parameters=True)


if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def enforce_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=10000")


class Base(DeclarativeBase):
    pass


def now():
    return datetime.now(UTC).replace(tzinfo=None)


SessionLocal = sessionmaker(engine, expire_on_commit=False)


def db():
    with SessionLocal() as session:
        yield session


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String(24), default="STUDENT")
    target_role: Mapped[str] = mapped_column(String(100), default="")


class Ticket(Base):
    __tablename__ = "auth_tickets"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[str] = mapped_column(String(10))
    expires: Mapped[datetime] = mapped_column(DateTime)


class RateBucket(Base):
    __tablename__ = "auth_limits"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    hits: Mapped[int] = mapped_column(Integer)
    expires: Mapped[datetime] = mapped_column(DateTime)


class Settings(Base):
    __tablename__ = "settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    registration_open: Mapped[bool] = mapped_column(Boolean, default=True)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def current_user(request: Request, session: Session = Depends(db)):
    token = request.cookies.get("iq_session", "")
    ticket = session.get(Ticket, digest(token))
    if not ticket or ticket.purpose != "login" or ticket.expires <= now():
        raise HTTPException(401, "Please sign in.")
    user = session.get(User, ticket.user_id)
    if user.role in {"ADMIN", "FACULTY", "PLACEMENT_OFFICER"}:
        session.info["staff_actor"] = user.id
    path = request.url.path.removeprefix("/api").removeprefix("/v1")
    expensive = path.startswith(
        ("/voice", "/coding/submissions", "/interviews", "/resumes", "/jobs", "/roadmap")
    )
    if path == "/auth/password" or (path == "/profile" and request.method == "DELETE"):
        from auth import limited

        limited(request, session, "reauthenticate", 12, subject=str(user.id))
    if request.method == "POST" and expensive:
        from auth import limited

        limited(request, session, "practice", 80, subject=str(user.id))
    return user


def pdf_report(title, lines):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        title=title,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=26 * mm,
        bottomMargin=22 * mm,
    )
    styles = getSampleStyleSheet()

    def clean(value):
        return escape(re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(value)))

    story = [Paragraph(clean(title), styles["Title"]), Spacer(1, 10)]
    headings = {
        "Weak bullet evidence",
        "Recommendations",
        "Practice questions",
        "Skill evidence",
        "Submitted source",
        "Requirement evidence",
    }
    styles["Title"].textColor = colors.HexColor("#202449")
    styles["BodyText"].leading = 14
    styles["Heading3"].textColor = colors.HexColor("#494096")
    for line in lines:
        heading = line in headings or re.match(r"Question \d+\.", str(line))
        style = styles["Heading3"] if heading and len(str(line)) < 400 else styles["BodyText"]
        story.append(Paragraph(clean(line).replace("\n", "<br/>"), style))

    def frame(canvas, document):
        canvas.setFillColor(colors.HexColor("#263c73"))
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(
            20 * mm, document.pagesize[1] - 16 * mm, "InterviewIQ   /   Practice report"
        )
        canvas.setFont("Helvetica", 9)
        canvas.drawRightString(
            document.pagesize[0] - 20 * mm, 12 * mm, f"InterviewIQ   |   {document.page}"
        )

    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    return Response(
        buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="interviewiq-report.pdf"'},
    )


class AuditEvent(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    action: Mapped[str] = mapped_column(String(16))
    resource: Mapped[str] = mapped_column(String(32))
    resource_id: Mapped[int | None] = mapped_column(Integer)


@event.listens_for(Session, "before_flush")
def audit_changes(session, _context, _instances):
    actor = session.info.get("staff_actor")
    if actor is None:
        return
    audited = {"users", "questions", "settings", "cohorts", "assignments"}
    for action, objects in (
        ("create", session.new),
        ("update", session.dirty),
        ("delete", session.deleted),
    ):
        for obj in list(objects):
            if getattr(obj, "__tablename__", None) in audited:
                session.add(
                    AuditEvent(
                        actor_id=actor,
                        action=action,
                        resource=obj.__tablename__,
                        resource_id=getattr(obj, "id", None),
                    )
                )
