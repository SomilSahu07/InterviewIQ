"""Public record contracts. Internal storage keys and credentials never belong here."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AccountView(BaseModel):
    id: int
    name: str
    email: str
    role: Literal["STUDENT", "FACULTY", "PLACEMENT_OFFICER", "ADMIN"]
    target_role: str


class RecordView(BaseModel):
    id: int
    created_at: datetime


class ResumeView(RecordView):
    filename: str
    analysis: dict


class JobView(RecordView):
    title: str
    resume_id: int
    analysis: dict


class SubmissionView(RecordView):
    problem_id: str
    language: str
    status: str
    results: list[dict]
    review: dict
    code: str


class TurnView(BaseModel):
    question: dict
    answer: str
    evaluation: dict
    speech: dict | None
    answered_at: datetime
    response_seconds: float


class InterviewView(RecordView):
    role: str
    type: str
    category: str | None
    difficulty: str
    status: Literal["CREATED", "IN_PROGRESS", "COMPLETED", "ABANDONED"]
    deadline: datetime
    completed_at: datetime | None
    count: int
    duration: int
    source: str
    mode: str
    allow_ai: bool = False
    current: dict | None
    history: list[TurnView]
    score: float | None
