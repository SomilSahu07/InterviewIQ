"""Practice indicators and explainable, evidence-ranked study plans."""

from collections import defaultdict
from datetime import UTC
from statistics import mean
from typing import Literal

from coding_practice import PROBLEMS
from core import User, current_user, db, digest
from fastapi import APIRouter, Depends, HTTPException
from institution import Assignment, Attempt, Membership, RoadmapCheck, result_for
from interviews import Interview
from practice import JobMatch, Resume, Submission
from pydantic import BaseModel
from retrieval import Question
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(prefix="")


def average(values):
    values = [v for v in values if v is not None]
    return round(mean(values), 1) if values else None


def stamp(t):
    return (t if t.tzinfo else t.replace(tzinfo=UTC)).astimezone(UTC).isoformat()


def evidence(s, user):
    def records(model):
        return list(
            s.scalars(select(model).where(model.user_id == user.id).order_by(model.id.desc()))
        )

    return records(Interview), records(Resume), records(JobMatch), records(Submission)


def trends(interviews):
    by_topic = defaultdict(list)
    scores = defaultdict(list)
    for interview in reversed(interviews):
        if interview.status != "COMPLETED":
            continue
        for turn in interview.history:
            question, ev = turn["question"], turn["evaluation"]
            by_topic[question["category"]].append((ev["score"], question["difficulty"]))
            scores[question["rubric"]].append(ev["score"])
            dims = ev["dimensions"]
            for metric in (
                "Communication",
                "Explanation and reasoning",
                "Structure and conciseness",
            ):
                if metric in dims:
                    scores["communication"].append(dims[metric])
    return by_topic, scores


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), s: Session = Depends(db)):
    interviews, resumes, jobs, coding = evidence(s, user)
    topics, scores = trends(interviews)
    done = [i for i in interviews if i.status == "COMPLETED"]
    judged = [c for c in coding if c.status in ("PASSED", "FAILED", "COMPILE_ERROR")]
    coding_accuracy = average(100 * (c.status == "PASSED") for c in judged)
    interview_avg = average(i.score for i in done)
    resume = resumes[0].analysis["completeness"] if resumes else None
    activities = sorted(
        [
            {"label": label(record), "date": stamp(record.created_at)}
            for rows, label in [
                (
                    interviews,
                    lambda i: f"{i.type} interview · {i.status.lower().replace('_', ' ')}",
                ),
                (resumes, lambda r: "Resume analyzed"),
                (jobs, lambda j: f"Matched {j.title}"),
                (coding, lambda c: f"Coding submission · {c.status.lower()}"),
            ]
            for record in rows
        ],
        key=lambda a: a["date"],
        reverse=True,
    )[:10]
    assignments = []
    by_id = {i.id: i for i in interviews}
    links = dict(
        s.execute(
            select(Attempt.assignment_id, Attempt.interview_id).where(Attempt.user_id == user.id)
        ).all()
    )
    for a in s.scalars(
        select(Assignment)
        .join(Membership, Membership.cohort_id == Assignment.cohort_id)
        .where(Membership.user_id == user.id)
        .order_by(Assignment.deadline)
    ):
        result = result_for(a, user, by_id.get(links.get(a.id)))
        assignments.append(
            dict(
                id=a.id,
                title=a.title,
                deadline=stamp(a.deadline),
                completed=result["completed"],
                interview_id=result["interview_id"],
            )
        )
    return dict(
        assessment_sources=sorted({t["evaluation"]["provider"] for i in done for t in i.history}),
        readiness=average([interview_avg, coding_accuracy, resume]),
        technical=average(scores["Technical"]),
        communication=average(scores["communication"]),
        hr=average(scores["HR"]),
        problem_solving=coding_accuracy,
        completed_interviews=len(done),
        coding_accuracy=coding_accuracy,
        resume_completeness=resume,
        job_match=jobs[0].analysis["score"] if jobs else None,
        weaknesses=sorted(
            [
                {
                    "topic": k,
                    "score": average(n for n, _ in vals),
                    "change": round(vals[-1][0] - vals[0][0], 1) if len(vals) > 1 else None,
                }
                for k, vals in topics.items()
            ],
            key=lambda r: r["score"],
        ),
        trend=[
            {"date": stamp(i.completed_at or i.created_at), "score": i.score}
            for i in reversed(done)
            if i.score is not None
        ],
        activities=activities,
        assignments=assignments,
    )


def priorities(topics, requirements, attempts):
    """Score current gaps; recent repeated weakness raises practice priority."""
    ranking = defaultdict(float)
    reasons = defaultdict(list)
    for req in requirements:
        if req["status"] == "exact":
            continue
        topic = req["skill"]
        ranking[topic] += (4 if req["importance"] == "required" else 2) * (
            1 if req["status"] == "missing" else 0.5
        )
        reasons[topic].append(
            f"{req['importance'].capitalize()} skill with {req['status']} resume evidence"
        )
    for topic, history in topics.items():
        recent = history[-3:]
        avg = mean(v for v, _ in recent)
        if avg >= 80:
            continue
        difficulty = {"Beginner": 1.2, "Intermediate": 1.0, "Advanced": 0.8}
        ranking[topic] += sum((100 - v) / 50 * difficulty[d] for v, d in recent)
        if len(recent) > 1 and recent[-1][0] > recent[0][0]:
            ranking[topic] *= 0.85
        reasons[topic].append(f"Last {len(recent)} practice answer(s) averaged {avg:.0f}/100")
    for topic, results in attempts.items():
        recent = results[-3:]
        misses = recent.count(False)
        if misses:
            ranking[topic] += 2 * misses
            reasons[topic].append(
                f"{misses} of your last {len(recent)} coding submissions needed a correction"
            )
    return [
        (k, round(ranking[k], 2), ". ".join(reasons[k]))
        for k in sorted(ranking, key=lambda t: (-ranking[t], t))
    ]


def plan(user, s, days):
    interviews, resumes, jobs, coding = evidence(s, user)
    topics, _ = trends(interviews)
    attempts = defaultdict(list)
    for c in reversed(coding):
        if c.status in ("PASSED", "FAILED", "COMPILE_ERROR"):
            attempts[PROBLEMS[c.problem_id]["category"]].append(c.status == "PASSED")
    entries = priorities(topics, jobs[0].analysis["requirements"] if jobs else [], attempts)
    if not entries:
        if interviews or resumes or coding:
            entries = [
                ("Mixed interview", 1, "Gather another sample to identify your next skill gap")
            ]
        else:
            return []
    checked = {
        c.item: c.completed
        for c in s.scalars(select(RoadmapCheck).where(RoadmapCheck.user_id == user.id))
    }
    questions = list(s.scalars(select(Question).order_by(Question.id)))
    items = []
    for d in range(days):
        topic, weight, reason = entries[d % len(entries)]
        phase = d // len(entries) % 3
        pool = [
            q
            for q in questions
            if (
                topic == "Mixed interview" and (not user.target_role or user.target_role in q.roles)
            )
            or topic.lower() in " ".join([q.category, q.prompt, *q.concepts]).lower()
        ]
        prompt = (
            pool[(d // len(entries)) % len(pool)].prompt
            if pool
            else f"Explain {topic} using an example from your own work."
        )
        activity = (
            [
                "Write an answer",
                "Compare your answer with a reference, then revise",
                "Answer aloud from memory",
            ][phase]
            + ". "
            + prompt
        )
        if topic in attempts:
            problem = next(p for p in PROBLEMS.values() if p["category"] == topic)
            prompt = problem["title"]
            activity = (
                f"In Coding practice, open {prompt}. "
                + [
                    "Trace the sample input by hand and identify a boundary case.",
                    "Revise your solution and compare its time and memory costs with the reference.",
                    "Reimplement the solution from memory and explain your invariant.",
                ][phase]
            )
        key = digest(f"{days}/{d}/{topic}/{prompt}/{phase}")
        items.append(
            dict(
                id=key,
                day=d + 1,
                week=d // 7 + 1,
                topic=topic,
                activity=activity,
                minutes=[20, 15, 10][phase],
                priority="High" if weight >= 4 else "Normal",
                reason=reason,
                completed=checked.get(key, False),
            )
        )
    return items


@router.get("/roadmap")
def roadmap(days: Literal["7", "30"] = "7", user=Depends(current_user), s: Session = Depends(db)):
    return {"items": plan(user, s, int(days))}


@router.post("/roadmap/wording")
def roadmap_wording(
    days: Literal["7", "30"] = "7", user=Depends(current_user), s: Session = Depends(db)
):
    from provider import StructuredProvider

    return StructuredProvider().roadmap(plan(user, s, int(days)))


class Check(BaseModel):
    completed: bool


@router.patch("/roadmap/{item}")
def check(item: str, data: Check, user=Depends(current_user), s: Session = Depends(db)):
    if not any(row["id"] == item for days in (7, 30) for row in plan(user, s, days)):
        raise HTTPException(404, "This activity is no longer in your current plan.")
    s.merge(RoadmapCheck(user_id=user.id, item=item, completed=data.completed))
    s.commit()
    return {"completed": data.completed}
