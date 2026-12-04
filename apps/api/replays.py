"""Claim a user-scoped request key before expensive work; commit it with its result."""

from core import Base, digest
from fastapi import HTTPException
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column


class RequestKey(Base):
    __tablename__ = "request_keys"
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    scope: Mapped[str] = mapped_column(String(50), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload_hash: Mapped[str] = mapped_column(String(64))
    result_id: Mapped[int | None] = mapped_column()


def claim(session, user_id, model, key, payload):
    if not key:
        return None, None
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert

    ins = pg_insert if session.bind.dialect.name == "postgresql" else sqlite_insert
    pk = (user_id, model.__tablename__, digest(key))
    fingerprint = digest(payload)
    inserted = session.scalar(
        ins(RequestKey)
        .values(user_id=user_id, scope=pk[1], token_hash=pk[2], payload_hash=fingerprint)
        .on_conflict_do_nothing()
        .returning(RequestKey.user_id)
    )
    entry = session.get(RequestKey, pk)
    if inserted:
        return entry, None
    if fingerprint != entry.payload_hash:
        raise HTTPException(409, "Request key already used with different input.")
    result = session.get(model, entry.result_id)
    if not result or result.user_id != user_id:
        raise HTTPException(410, "The previous result was removed.")
    return entry, result


def save_claim(session, record, entry):
    session.add(record)
    session.flush()
    if entry:
        entry.result_id = record.id
    session.commit()
