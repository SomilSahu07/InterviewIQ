"""Reproducible recommendation, rater and local API measurements."""

import argparse
import csv
import json
import math
import os
import secrets
import sys
import tempfile
from pathlib import Path
from statistics import correlation, mean, median
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))


def average_ranks(scores):
    """One-based ranks with the average rank for ties."""
    positions = {}
    for rank, value in enumerate(sorted(scores), 1):
        positions.setdefault(value, []).append(rank)
    return [mean(positions[x]) for x in scores]


def assess_raters(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) < 2 or len({r["answer_id"] for r in rows}) != len(rows):
        raise ValueError("Supply at least two distinct answer IDs")
    values = [[float(r[k]) for k in ("model_score", "rater_a", "rater_b")] for r in rows]
    if any(not math.isfinite(v) or not 0 <= v <= 100 for row in values for v in row):
        raise ValueError("All scores must be finite and between 0 and 100.")
    model, a, b = map(list, zip(*values, strict=True))
    consensus = [(x + y) / 2 for x, y in zip(a, b, strict=True)]
    ranks1, ranks2 = average_ranks(model), average_ranks(consensus)
    return {
        "answers": len(rows),
        "mean_absolute_error": round(
            mean(abs(x - y) for x, y in zip(model, consensus, strict=True)), 3
        ),
        "spearman": round(correlation(ranks1, ranks2), 3)
        if len(set(ranks1)) > 1 and len(set(ranks2)) > 1
        else None,
        "mean_absolute_rater_disagreement": round(
            mean(abs(x - y) for x, y in zip(a, b, strict=True)), 3
        ),
    }


def recommendation():
    from analytics import priorities

    data = json.loads((ROOT / "tests/fixtures/recommendation_eval.json").read_text())
    top_one = []
    reciprocal = []
    for case in data:
        ranked = [r[0] for r in priorities(case["history"], case["requirements"], case["coding"])]
        first = next(
            (rank for rank, name in enumerate(ranked, 1) if name in case["relevant"]), None
        )
        top_one.append(first == 1)
        reciprocal.append(1 / first if first else 0)
    return {
        "synthetic_cases": len(data),
        "relevance_at_1": round(mean(top_one), 3),
        "MRR": round(mean(reciprocal), 3),
    }


def latency(repeats):
    # Called before imports that initialize the app's SQLAlchemy engine.
    if "core" in sys.modules:
        raise RuntimeError("Run the latency benchmark in a fresh process.")
    with tempfile.TemporaryDirectory(prefix="iq-benchmark-") as run_dir:
        os.environ.update(
            DATABASE_URL="sqlite:///" + str(Path(run_dir) / "bench.db"),
            APP_ENV="development",
            OPENAI_API_KEY="",
            JUDGE0_URL="",
            APP_ORIGIN="http://testserver",
        )
        from fastapi.testclient import TestClient
        from main import app

        with TestClient(app) as client:
            registered = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Synthetic learner",
                    "email": "benchmark@example.org",
                    "password": secrets.token_urlsafe(20),
                },
            )
            registered.raise_for_status()
            started = client.post("/api/v1/interviews", json={"count": 1}).json()
            client.post(
                f"/api/v1/interviews/{started['id']}/answers",
                json={
                    "question_id": started["current"]["id"],
                    "answer": "I would test this design using a small example.",
                },
            ).raise_for_status()
            result = {}
            for path in [
                "/api/v1/health",
                "/api/v1/questions",
                "/api/v1/dashboard",
                "/api/v1/roadmap?days=7",
            ]:
                client.get(path).raise_for_status()
                timings = []
                for _ in range(repeats):
                    start = perf_counter()
                    response = client.get(path)
                    response.raise_for_status()
                    timings.append((perf_counter() - start) * 1000)
                result[path] = {
                    "requests": repeats,
                    "p50_ms": round(median(timings), 2),
                    "p95_ms": round(sorted(timings)[math.ceil(0.95 * repeats) - 1], 2),
                }
        from core import engine

        engine.dispose()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--ratings", type=Path, help="Private CSV of independently collected ratings."
    )
    parser.add_argument(
        "--latency",
        action="store_true",
        help="Measure in-process ASGI round trips on temporary SQLite.",
    )
    parser.add_argument("--repeats", type=int, default=30)
    args = parser.parse_args()
    if not 2 <= args.repeats <= 1000:
        parser.error("Choose between 2 and 1,000 repetitions.")
    results = {}
    if args.latency:
        results["local_api_latency"] = latency(args.repeats)
    results["recommendation"] = recommendation()
    results["rating_input"] = (
        "Caller-supplied CSV"
        if args.ratings
        else "ILLUSTRATIVE invented values; no human participants"
    )
    results["rating_metrics"] = assess_raters(
        args.ratings or ROOT / "tests/fixtures/illustrative_ratings.csv"
    )
    print(json.dumps(results, indent=2))
