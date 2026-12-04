import os
import secrets
import smtplib
import ssl
from datetime import UTC, timedelta
from email.message import EmailMessage
from pathlib import Path
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from core import PRODUCTION, RateBucket, Settings, Ticket, User, current_user, db, digest, now
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from views import AccountView

router = APIRouter(prefix="")
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_urlsafe(32))
Password = Annotated[str, Field(min_length=10, max_length=256)]


class Login(BaseModel):
    email: EmailStr
    password: SecretStr = Field(max_length=256)


class Register(BaseModel):
    email: EmailStr
    password: Password
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")


class Forgot(BaseModel):
    email: EmailStr


class Reset(BaseModel):
    token: str = Field(max_length=160)
    password: Password


class Change(BaseModel):
    current_password: SecretStr = Field(max_length=256)
    password: Password


class Confirm(BaseModel):
    password: SecretStr = Field(max_length=256)


class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")
    target_role: str = Field(default="", max_length=100)


def limited(request, session, action, limit, subject=None):
    # Atomic shared bucket, including across workers. Never trust forwarded IP headers here.
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert

    instant = now()
    window = int(instant.replace(tzinfo=UTC).timestamp()) // 900
    identity = subject or (request.client.host if request.client else "local")
    key = digest(f"{identity}|{action}|{window}")
    insert = pg_insert if session.bind.dialect.name == "postgresql" else sqlite_insert
    session.execute(delete(RateBucket).where(RateBucket.expires <= instant))
    stmt = insert(RateBucket).values(key=key, hits=1, expires=instant + timedelta(minutes=16))
    hits = session.scalar(
        stmt.on_conflict_do_update(
            index_elements=["key"], set_={"hits": RateBucket.hits + 1}
        ).returning(RateBucket.hits)
    )
    session.commit()
    if hits > limit:
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")


def user_info(user):
    return {key: getattr(user, key) for key in ("id", "email", "name", "role", "target_role")}


def verify(encoded, password):
    try:
        return hasher.verify(encoded, password.get_secret_value())
    except VerificationError:
        return False


def ticket(session, user, purpose, seconds):
    raw = secrets.token_urlsafe(40)
    session.execute(delete(Ticket).where(Ticket.expires <= now()))
    session.add(
        Ticket(
            digest=digest(raw),
            user_id=user.id,
            purpose=purpose,
            expires=now() + timedelta(seconds=seconds),
        )
    )
    return raw


def sign_in(session, user, response):
    raw = ticket(session, user, "login", 43200)
    session.commit()
    response.set_cookie(
        "iq_session", raw, max_age=43200, httponly=True, secure=PRODUCTION, samesite="lax", path="/"
    )
    return user_info(user)


@router.post("/auth/register", response_model=AccountView, status_code=201)
def register(data: Register, request: Request, response: Response, session: Session = Depends(db)):
    limited(request, session, "register", 25)
    if str(data.email).lower().endswith("@demo.example.org"):
        raise HTTPException(403, "This domain is reserved for the development seed.")
    settings = session.get(Settings, 1)
    if settings and not settings.registration_open:
        raise HTTPException(403, "Registration is closed.")
    user = User(
        name=data.name.strip(),
        email=str(data.email).lower(),
        password_hash=hasher.hash(data.password),
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "This address cannot be registered.")
    return sign_in(session, user, response)


@router.post("/auth/login", response_model=AccountView)
def login(data: Login, request: Request, response: Response, session: Session = Depends(db)):
    limited(request, session, "ip-login", 300)
    limited(request, session, "login", 20, subject=str(data.email).lower())
    user = session.scalar(
        select(User).where(User.email == str(data.email).lower()).with_for_update()
    )
    if not verify(user.password_hash if user else dummy_hash, data.password) or not user:
        raise HTTPException(401, "Email or password is incorrect.")
    return sign_in(session, user, response)


@router.post("/auth/logout")
def logout(request: Request, response: Response, session: Session = Depends(db)):
    session.execute(
        delete(Ticket).where(Ticket.digest == digest(request.cookies.get("iq_session", "")))
    )
    session.commit()
    response.delete_cookie("iq_session", path="/")
    return {"ok": True}


@router.get("/profile", response_model=AccountView)
def profile(user: User = Depends(current_user)):
    return user_info(user)


@router.patch("/profile", response_model=AccountView)
def edit(data: Profile, user: User = Depends(current_user), session: Session = Depends(db)):
    user.name, user.target_role = data.name.strip(), data.target_role.strip()
    session.commit()
    return user_info(user)


def deliver(email, raw):
    msg = EmailMessage()
    msg["Subject"] = "Reset your InterviewIQ password"
    msg["To"] = email
    msg["From"] = os.getenv("MAIL_FROM", "interviewiq@localhost")
    msg.set_content(f"Enter this one-time reset code in InterviewIQ within 20 minutes:\n\n{raw}")
    if host := os.getenv("SMTP_HOST"):
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if os.getenv("SMTP_USER"):
                smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(msg)
    elif not PRODUCTION:
        directory = Path(os.getenv("MAIL_DIR", ".data/mail"))
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        path = directory / (secrets.token_hex(16) + ".eml")
        with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as stream:
            stream.write(msg.as_bytes())
    else:
        raise RuntimeError("Missing SMTP configuration")


@router.post("/auth/forgot")
def forgot(data: Forgot, request: Request, session: Session = Depends(db)):
    limited(request, session, "forgot", 12)
    if PRODUCTION and not os.getenv("SMTP_HOST"):
        raise HTTPException(503, "Password reset email is unavailable.")
    user = session.scalar(select(User).where(User.email == str(data.email).lower()))
    if user:
        session.execute(delete(Ticket).where(Ticket.user_id == user.id, Ticket.purpose == "reset"))
        raw = ticket(session, user, "reset", 1200)
        session.flush()
        try:
            deliver(user.email, raw)
            session.commit()
        except (OSError, smtplib.SMTPException):
            session.rollback()
    return {"message": "If the address is registered, a reset code will arrive."}


@router.post("/auth/reset")
def reset(data: Reset, request: Request, session: Session = Depends(db)):
    limited(request, session, "reset", 20)
    user_id = session.scalar(
        delete(Ticket)
        .where(
            Ticket.digest == digest(data.token), Ticket.purpose == "reset", Ticket.expires > now()
        )
        .returning(Ticket.user_id)
    )
    if not user_id:
        raise HTTPException(400, "Invalid or expired code.")
    session.get(User, user_id).password_hash = hasher.hash(data.password)
    session.execute(delete(Ticket).where(Ticket.user_id == user_id))
    session.commit()
    return {"ok": True}


@router.post("/auth/password", response_model=AccountView)
def change(
    data: Change,
    response: Response,
    user: User = Depends(current_user),
    session: Session = Depends(db),
):
    if not verify(user.password_hash, data.current_password):
        raise HTTPException(403, "Current password is incorrect.")
    user.password_hash = hasher.hash(data.password)
    session.execute(delete(Ticket).where(Ticket.user_id == user.id))
    return sign_in(session, user, response)


@router.delete("/profile")
def remove(
    data: Confirm,
    response: Response,
    user: User = Depends(current_user),
    session: Session = Depends(db),
):
    if not verify(user.password_hash, data.password):
        raise HTTPException(403, "Password is incorrect.")
    from practice import purge_files

    purge_files(session, user.id)
    session.delete(user)
    session.commit()
    response.delete_cookie("iq_session", path="/")
    return {"ok": True}
