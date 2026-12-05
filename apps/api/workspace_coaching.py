"""Gemini coaching from reviewed question-bank material and fixed analysis labels."""

import json
import os
from functools import lru_cache

import httpx
from bank import curated
from mcq import choices
from resume_nlp import SKILLS

MODEL = "gemini-3.5-flash"
BANK = {row["prompt"]: row for row in curated()}
TASKS = {
    "resume": "Suggest one concrete next edit to a resume given these document checks. Give a short fill-in template if useful. Never invent an achievement or a number.",
    "job": "Suggest a practical exercise for one missing or partial job skill and a way to demonstrate it. If all recognized skills match, suggest how to prepare evidence for an interview.",
    "interview": "Explain the key idea behind this multiple-choice answer and one way to remember it. Respect the supplied grade. For a contextual question, coach how to support an answer with evidence.",
}


@lru_cache(maxsize=512)
def _generate(task, payload):
    response = httpx.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={
            "systemInstruction": {
                "parts": [{"text": TASKS[task] + " Use plain text, no more than 65 words."}]
            },
            "contents": [{"parts": [{"text": payload}]}],
            "generationConfig": {"maxOutputTokens": 1800},
        },
        timeout=40,
    )
    response.raise_for_status()
    candidate = response.json()["candidates"][0]
    if candidate.get("finishReason") != "STOP":
        raise ValueError("Incomplete coaching")
    note = " ".join(
        p["text"].strip()
        for p in candidate["content"]["parts"]
        if p.get("text") and not p.get("thought")
    ).strip()
    if not note:
        raise ValueError("Empty coaching")
    return note


def coach(task, payload):
    if os.getenv("GEMINI_API_KEY"):
        try:
            return _generate(task, json.dumps(payload, sort_keys=True))
        except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError, IndexError):
            pass
    return None


def resume_tip(analysis):
    return coach(
        "resume",
        {
            "missing_sections": analysis["missing"],
            "skills": [s["skill"] for s in analysis["skills"] if s["skill"] in SKILLS][:10],
            "weak_bullet_count": len(analysis["weak_bullets"]),
        },
    )


def job_tip(analysis):
    return coach(
        "job",
        {
            "coverage": analysis["score"],
            "requirements": [
                (r["skill"], r["status"]) for r in analysis["requirements"] if r["skill"] in SKILLS
            ][:20],
        },
    )


def interview_tip(question, correct, answer):
    row = BANK.get(question["prompt"])
    payload = {"correct": correct}
    if row and answer in choices(row):
        payload.update(question=row["prompt"], reference=row["reference"], selection=answer)
    else:
        payload["exercise"] = (
            "Choose an evidence-supported response to a contextual interview question."
        )
    return coach("interview", payload)
