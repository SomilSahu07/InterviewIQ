"""Evaluate original synthetic fixtures; --semantic explicitly calls the embedding API."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))
from resume_nlp import SKILLS, analyze_resume, extract_skills, match_job  # noqa: E402


def evaluate(semantic=False):
    data = json.loads((ROOT / "tests/fixtures/practice_eval.json").read_text())
    summary = {}
    for method in ("literal keyword", "normalized dictionary"):
        tp = fp = fn = 0
        for row in data["skills"]:
            expected = set(row["gold"])
            found = (
                {
                    s
                    for s in SKILLS
                    if re.search(
                        r"(?<![\w+#])" + re.escape(s) + r"(?![\w+#])",
                        row["text"],
                        re.IGNORECASE,
                    )
                }
                if method == "literal keyword"
                else {x["skill"] for x in extract_skills(row["text"])}
            )
            tp += len(found & expected)
            fp += len(found - expected)
            fn += len(expected - found)
        summary[method] = {
            "precision": tp / (tp + fp) if tp + fp else 0,
            "recall": tp / (tp + fn) if tp + fn else 0,
            "micro_f1": 2 * tp / (2 * tp + fp + fn),
            "examples": len(data["skills"]),
        }
    for enabled in [False, True] if semantic else [False]:
        correct = available = 0
        for row in data["matches"]:
            result = match_job(row["job"], analyze_resume(row["resume"]), enabled)
            if enabled and result["semantic_provider"] != "OpenAI embeddings":
                continue
            available += 1
            correct += int(result["requirements"][0]["status"] == row["gold"])
        summary["semantic-assisted match" if enabled else "dictionary match"] = {
            "accuracy": correct / available if available else None,
            "evaluated": available,
            "examples": len(data["matches"]),
        }
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--semantic",
        action="store_true",
        help="Send the synthetic match fixtures to the configured embedding provider",
    )
    print(json.dumps(evaluate(parser.parse_args().semantic), indent=2))
