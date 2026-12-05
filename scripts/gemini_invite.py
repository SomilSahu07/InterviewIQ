"""Create an account-bound invitation for an eligible tester. Run on the operator's machine."""

import argparse
import hashlib
import hmac
import os
from getpass import getpass
from pathlib import Path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New private file for the tester's invitation")
    args = parser.parse_args()
    email = input("Tester's InterviewIQ email: ").strip().lower()
    if "@" not in email:
        parser.error("Enter the email address used to sign in.")
    key = os.getenv("GEMINI_INVITE_SECRET") or getpass("Invitation signing secret: ")
    if not key:
        parser.error("A signing secret is required.")
    code = hmac.new(key.encode(), email.encode(), hashlib.sha256).hexdigest()
    with os.fdopen(os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
        out.write(code + "\n")
