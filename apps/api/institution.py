import csv
import io
import os
from datetime import UTC, datetime
from statistics import mean
from typing import Annotated, Literal

from core import Base, Settings, User, current_user, db, now
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

router = APIRouter(prefix="")


class Cohort(Base):
    __tablename__ = "cohorts"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    faculty_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))


class Membership(Base):
    __tablename__ = "memberships"
    cohort_id: Mapped[int] = mapped_column(
        ForeignKey("cohorts.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )


class Assignment(Base):
    __tablename__ = "assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    cohort_id: Mapped[int] = mapped_column(ForeignKey("cohorts.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(140))
    category: Mapped[str] = mapped_column(String(64))
    difficulty: Mapped[str] = mapped_column(String(16))
    deadline: Mapped[datetime] = mapped_column(DateTime)
    question_ids: Mapped[list] = mapped_column(JSON, default=list)


class Attempt(Base):
    __tablename__ = "assigned_attempts"
    assignment_id: Mapped[int] = mapped_column(
        ForeignKey("assignments.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    interview_id: Mapped[int] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), unique=True
    )


class RoadmapCheck(Base):
    __tablename__ = "roadmap_checks"
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    item: Mapped[str] = mapped_column(String(64), primary_key=True)
    completed: Mapped[bool] = mapped_column(Boolean)


class DailyUsage(Base):
    __tablename__ = "daily_usage"
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    requests: Mapped[int] = mapped_column(default=0)
    errors: Mapped[int] = mapped_column(default=0)


class CohortInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    faculty_id: int
    student_ids: list[int] = Field(max_length=1000)


class AssignmentInput(BaseModel):
    cohort_id: int
    title: str = Field(min_length=1, max_length=140)
    category: str = Field(max_length=64)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    deadline: datetime
    question_ids: list[str] = Field(default_factory=list, max_length=12)


class RoleInput(BaseModel):
    role: Literal["STUDENT", "FACULTY", "PLACEMENT_OFFICER", "ADMIN"]


class SettingInput(BaseModel):
    registration_open: bool


def admin(user=Depends(current_user)):
    if user.role != "ADMIN":
        raise HTTPException(403, "Administrator access required.")
    return user


def faculty(user=Depends(current_user)):
    if user.role not in ("FACULTY", "PLACEMENT_OFFICER", "ADMIN"):
        raise HTTPException(403, "Faculty access required.")
    return user


def cohort_for(s, user, cohort_id):
    cohort = s.get(Cohort, cohort_id)
    if not cohort or (user.role != "ADMIN" and cohort.faculty_id != user.id):
        raise HTTPException(404, "Cohort unavailable.")
    return cohort


def roster(s, cohort_id):
    return list(
        s.scalars(
            select(User)
            .join(Membership, Membership.user_id == User.id)
            .where(Membership.cohort_id == cohort_id, User.role == "STUDENT")
            .order_by(User.id)
        )
    )


def cohort_view(s, c):
    return {
        "id": c.id,
        "name": c.name,
        "faculty_id": c.faculty_id,
        "students": [{"id": u.id, "name": u.name} for u in roster(s, c.id)],
    }


def assessment_result(s, a, u):
    from interviews import Interview

    link = s.get(Attempt, (a.id, u.id))
    i = s.get(Interview, link.interview_id) if link else None
    return result_for(a, u, i)


def result_for(a, u, i):
    complete = bool(
        i
        and i.status == "COMPLETED"
        and len(i.history) >= i.config["count"]
        and i.completed_at
        and i.completed_at <= a.deadline
    )
    return {
        "student": u.name,
        "completed": complete,
        "score": i.score if complete else None,
        "interview_id": i.id if i else None,
    }


def assignment_view(s, a, results=None):
    if results is None:
        results = [assessment_result(s, a, u) for u in roster(s, a.cohort_id)]
    scores = [r["score"] for r in results if r["score"] is not None]
    average = round(mean(scores), 1) if scores else None
    return {
        "id": a.id,
        "cohort_id": a.cohort_id,
        "title": a.title,
        "category": a.category,
        "difficulty": a.difficulty,
        "deadline": a.deadline.isoformat() + "Z",
        "results": results,
        "average": average,
        "weak_topics": [a.category] if average is not None and average < 60 else [],
        "question_ids": a.question_ids,
    }


@router.get("/faculty")
def faculty_dashboard(user=Depends(faculty), s: Session = Depends(db)):
    stmt = select(Cohort)
    if user.role != "ADMIN":
        stmt = stmt.where(Cohort.faculty_id == user.id)
    cohorts = list(s.scalars(stmt))
    from collections import defaultdict

    from interviews import Interview

    ids = [c.id for c in cohorts]
    members = defaultdict(list)
    for cid, student in s.execute(
        select(Membership.cohort_id, User)
        .join(User, User.id == Membership.user_id)
        .where(Membership.cohort_id.in_(ids), User.role == "STUDENT")
        .order_by(User.id)
    ):
        members[cid].append(student)
    assigned = list(
        s.scalars(
            select(Assignment)
            .where(Assignment.cohort_id.in_(ids))
            .order_by(Assignment.deadline.desc())
        )
    )
    linked = {
        (aid, uid): i
        for aid, uid, i in s.execute(
            select(Attempt.assignment_id, Attempt.user_id, Interview)
            .join(Interview, Interview.id == Attempt.interview_id)
            .where(Attempt.assignment_id.in_([a.id for a in assigned]))
        )
    }
    return {
        "cohorts": [
            {
                "id": c.id,
                "name": c.name,
                "faculty_id": c.faculty_id,
                "students": [{"id": u.id, "name": u.name} for u in members[c.id]],
            }
            for c in cohorts
        ],
        "assignments": [
            assignment_view(
                s, a, [result_for(a, u, linked.get((a.id, u.id))) for u in members[a.cohort_id]]
            )
            for a in assigned
        ],
    }


@router.post("/faculty/assignments", status_code=201)
def create_assignment(data: AssignmentInput, user=Depends(faculty), s: Session = Depends(db)):
    from retrieval import Question

    cohort_for(s, user, data.cohort_id)
    deadline = data.deadline
    if deadline.tzinfo:
        deadline = deadline.astimezone(UTC).replace(tzinfo=None)
    if deadline <= now():
        raise HTTPException(422, "Choose a future deadline.")
    pool = s.scalars(
        select(Question.id).where(
            Question.category == data.category, Question.difficulty == data.difficulty
        )
    ).all()
    ids = list(dict.fromkeys(data.question_ids or [str(i) for i in sorted(pool)[:5]]))
    if not ids or not set(ids) <= set(map(str, pool)):
        raise HTTPException(422, "Select available questions for this category and difficulty.")
    a = Assignment(
        **data.model_dump(exclude={"deadline", "question_ids"}), deadline=deadline, question_ids=ids
    )
    s.add(a)
    s.commit()
    return assignment_view(s, a)


@router.delete("/faculty/assignments/{aid}")
def remove_assignment(aid: int, user=Depends(faculty), s: Session = Depends(db)):
    a = s.get(Assignment, aid)
    if not a:
        raise HTTPException(404)
    cohort_for(s, user, a.cohort_id)
    s.delete(a)
    s.commit()
    return {"ok": True}


@router.get("/faculty/export/{aid}")
def export(aid: int, user=Depends(faculty), s: Session = Depends(db)):
    a = s.get(Assignment, aid)
    if not a:
        raise HTTPException(404)
    cohort_for(s, user, a.cohort_id)
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["Student", "Completed", "Practice score (local DEMO)"])
    for row in assignment_view(s, a)["results"]:
        name = row["student"]
        if name.lstrip().startswith(("=", "+", "-", "@")) or name[:1] in ["\r", "\t", "\n"]:
            name = "'" + name
        writer.writerow([name, row["completed"], row["score"]])
    return Response(
        stream.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="assessment-summary.csv"'},
    )


@router.post("/assignments/{aid}/start")
def start(aid: int, user=Depends(current_user), s: Session = Depends(db)):
    from interviews import InterviewConfig, start_interview
    from sqlalchemy.exc import IntegrityError

    a = s.scalar(select(Assignment).where(Assignment.id == aid).with_for_update())
    if user.role != "STUDENT" or not a or not s.get(Membership, (a.cohort_id, user.id)):
        raise HTTPException(404, "Assignment unavailable.")
    if previous := s.get(Attempt, (aid, user.id)):
        return {"id": previous.interview_id}
    if a.deadline <= now():
        raise HTTPException(409, "This assessment has closed.")
    # Bind the assignment to the interview in one database transaction.
    kind = {"hr": "HR", "behavioral": "Behavioral"}.get(a.category.lower(), "Technical")
    config = InterviewConfig(
        mode="MCQ",
        role="Software Engineer",
        type=kind,
        category=a.category,
        difficulty=a.difficulty,
        count=len(a.question_ids),
        question_ids=a.question_ids,
    )
    interview = start_interview(s, user, config, commit=False)
    s.add(Attempt(assignment_id=aid, user_id=user.id, interview_id=interview["id"]))
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        attempt = s.get(Attempt, (aid, user.id))
        if not attempt:
            raise
        return {"id": attempt.interview_id}
    return interview


@router.get("/admin")
def admin_dashboard(user=Depends(admin), s: Session = Depends(db)):
    cfg = s.get(Settings, 1)
    usage = s.get(DailyUsage, now().date().isoformat())
    rosters = {}
    for cid, uid, name in s.execute(
        select(Membership.cohort_id, User.id, User.name)
        .join(User, User.id == Membership.user_id)
        .where(User.role == "STUDENT")
        .order_by(User.id)
    ):
        rosters.setdefault(cid, []).append({"id": uid, "name": name})
    return {
        "users": [
            {"id": u.id, "name": u.name, "role": u.role}
            for u in s.scalars(select(User).order_by(User.id))
        ],
        "cohorts": [
            {
                "id": c.id,
                "name": c.name,
                "faculty_id": c.faculty_id,
                "students": rosters.get(c.id, []),
            }
            for c in s.scalars(select(Cohort))
        ],
        "settings": {"registration_open": cfg.registration_open if cfg else True},
        "providers": {
            "database": "Connected",
            "openai": "Configured (unverified)" if os.getenv("OPENAI_API_KEY") else "DEMO",
            "runner": "Configured (unverified)" if os.getenv("JUDGE0_URL") else "Unavailable",
        },
        "usage": {
            "requests_today": usage.requests if usage else 0,
            "server_errors_today": usage.errors if usage else 0,
        },
    }


@router.patch("/admin/users/{uid}")
def set_role(uid: int, data: RoleInput, user=Depends(admin), s: Session = Depends(db)):
    from core import Ticket
    from sqlalchemy import delete

    target = s.get(User, uid)
    if not target:
        raise HTTPException(404)
    if uid == user.id and data.role != "ADMIN":
        raise HTTPException(409, "Another administrator must change your role.")
    if target.role != data.role:
        target.role = data.role
        s.execute(delete(Ticket).where(Ticket.user_id == uid))
        if data.role != "STUDENT":
            s.execute(delete(Membership).where(Membership.user_id == uid))
        s.commit()
    return {"id": uid, "role": target.role}


@router.post("/admin/cohorts", status_code=201)
def create_cohort(data: CohortInput, user=Depends(admin), s: Session = Depends(db)):
    c = Cohort()
    update_cohort(s, c, data)
    return cohort_view(s, c)


def update_cohort(s, c, data):
    owner = s.get(User, data.faculty_id)
    ids = set(data.student_ids)
    if not owner or owner.role not in ("FACULTY", "PLACEMENT_OFFICER"):
        raise HTTPException(422, "Select a faculty or placement officer.")
    if s.scalar(select(func.count(User.id)).where(User.id.in_(ids), User.role == "STUDENT")) != len(
        ids
    ):
        raise HTTPException(422, "Select registered students.")
    c.name, c.faculty_id = data.name, data.faculty_id
    s.add(c)
    s.flush()
    from sqlalchemy import delete

    s.execute(delete(Membership).where(Membership.cohort_id == c.id))
    s.add_all(Membership(user_id=uid, cohort_id=c.id) for uid in ids)
    s.commit()


@router.put("/admin/cohorts/{cid}")
def edit_cohort(cid: int, data: CohortInput, user=Depends(admin), s: Session = Depends(db)):
    c = cohort_for(s, user, cid)
    update_cohort(s, c, data)
    return cohort_view(s, c)


@router.patch("/admin/settings")
def set_settings(data: SettingInput, user=Depends(admin), s: Session = Depends(db)):
    s.merge(Settings(id=1, registration_open=data.registration_open))
    s.commit()
    return data


class BankInput(BaseModel):
    prompt: str = Field(min_length=8, max_length=1000)
    category: str = Field(min_length=1, max_length=64)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    roles: list[str] = Field(min_length=1, max_length=7)
    concepts: list[Annotated[str, Field(min_length=1, max_length=120)]] = Field(
        min_length=1, max_length=20
    )
    reference: str = Field(min_length=8, max_length=4000)
    rubric: Literal["Technical", "HR", "Behavioral"]


def write_question(s, q, data):
    from bank import ROLES
    from retrieval import question_dict

    if not set(data.roles) <= set(ROLES):
        raise HTTPException(422, "Select supported interview roles.")
    for key, value in data.model_dump().items():
        setattr(q, key, value)
    q.embedding = q.embedding_model = None
    s.add(q)
    s.commit()
    return question_dict(q)


@router.post("/admin/questions", status_code=201)
def add_question(data: BankInput, user=Depends(admin), s: Session = Depends(db)):
    from retrieval import Question

    return write_question(s, Question(), data)


def free_question(s, qid):
    from retrieval import Question

    q = s.get(Question, qid)
    if not q:
        raise HTTPException(404)
    if any(
        str(qid) in a.question_ids
        for a in s.scalars(select(Assignment).where(Assignment.deadline > now()))
    ):
        raise HTTPException(409, "This question belongs to an open assessment.")
    return q


@router.put("/admin/questions/{qid}")
def edit_question(qid: int, data: BankInput, user=Depends(admin), s: Session = Depends(db)):
    return write_question(s, free_question(s, qid), data)


@router.delete("/admin/questions/{qid}")
def delete_question(qid: int, user=Depends(admin), s: Session = Depends(db)):
    s.delete(free_question(s, qid))
    s.commit()
    return {"ok": True}
