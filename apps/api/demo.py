"""Create fictional, empty accounts only on an explicitly selected development database."""

import os
import secrets
from pathlib import Path

from auth import hasher
from core import User
from institution import Cohort, Membership
from sqlalchemy import select


def seed_demo(session):
    if os.getenv("APP_ENV", "development") != "development":
        raise RuntimeError("Demo accounts require APP_ENV=development.")
    root = Path(os.getenv("DEMO_DIR", ".data/demo"))
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    users = {}
    for role in ("STUDENT", "FACULTY", "PLACEMENT_OFFICER", "ADMIN"):
        handle = role.lower()
        email = f"{handle}@demo.example.org"
        user = session.scalar(select(User).where(User.email == email))
        path = root / (handle + ".txt")
        if user:
            if not path.exists():
                raise RuntimeError(
                    "An account already uses a demo address. Use an isolated development database."
                )
        else:
            password = secrets.token_urlsafe(20)
            with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
                f.write(f"{email}\n{password}\n")
            user = User(
                email=email,
                name=f"Demo {handle.replace('_', ' ').title()}",
                role=role,
                password_hash=hasher.hash(password),
            )
            session.add(user)
            session.flush()
        users[role] = user
    for role in ("FACULTY", "PLACEMENT_OFFICER"):
        if not session.scalar(select(Cohort).where(Cohort.faculty_id == users[role].id)):
            c = Cohort(name="Placement practice · " + role.title(), faculty_id=users[role].id)
            session.add(c)
            session.flush()
            session.add(Membership(user_id=users["STUDENT"].id, cohort_id=c.id))
    session.commit()
    print(f"Development credentials are stored in private files under {root}.")
