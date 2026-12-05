"""Draft practice material using only the public question bank."""

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from bank import curated

MODEL = "gemini-3.5-flash"


def main():
    rows = curated()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question_id", type=int, choices=range(1, len(rows) + 1))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        parser.exit(1, "Add the GEMINI_API_KEY secret before running.\n")
    row = rows[args.question_id - 1]
    prompt = (
        "Draft one new interview practice question inspired by the public example below. "
        "Give three plausible choices with exactly one correct option. Label the correct option and explain why. Use fictional "
        "examples. The material will be reviewed before publication.\n" + json.dumps(row)
    )
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=45) as response:
            result = json.load(response)
    except HTTPError as error:
        sys.exit(f"Gemini returned HTTP {error.code}. Check key permissions, model and free quota.")
    for candidate in result.get("candidates", []):
        if candidate.get("finishReason") == "STOP":
            draft = "\n".join(
                part["text"]
                for part in candidate.get("content", {}).get("parts", [])
                if part.get("text") and not part.get("thought")
            ).strip()
            if draft:
                args.output.write_text(draft + "\n", encoding="utf-8")
                return
    sys.exit("Gemini returned no completed draft.")


if __name__ == "__main__":
    main()
