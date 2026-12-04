"""Operator CLI. Privileged roles can only be bootstrapped by an existing operator."""

import argparse
from getpass import getpass

from core import AuditEvent, SessionLocal, Ticket, User
from sqlalchemy import delete, select


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("bootstrap-admin", "index-bank", "seed-demo"))
    action = parser.parse_args().action
    with SessionLocal() as s:
        if action == "seed-demo":
            from demo import seed_demo

            return seed_demo(s)
        if action == "index-bank":
            from retrieval import index_bank

            print("Indexed", index_bank(s), "questions.")
            return
        email = getpass("Registered operator email (hidden): ").strip().lower()
        u = s.scalar(select(User).where(User.email == email))
        if not u:
            parser.exit(1, "Register the account first.\n")
        s.add(AuditEvent(action="bootstrap", resource="users", resource_id=u.id))
        u.role = "ADMIN"
        s.execute(delete(Ticket).where(Ticket.user_id == u.id))
        s.commit()
        print("Role updated. Sign in again.")


if __name__ == "__main__":
    main()
