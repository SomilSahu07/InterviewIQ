import os
from contextlib import asynccontextmanager

import analytics
import auth
import gemini_practice
import institution
import interviews
import practice
from core import PRODUCTION, Base, SessionLocal, engine, now
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from institution import DailyUsage
from retrieval import seed_bank
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool
from starlette.middleware.cors import CORSMiddleware
from transport import BodyLimit


@asynccontextmanager
async def lifespan(app):
    if PRODUCTION and (
        not os.getenv("APP_ORIGIN", "").startswith("https://")
        or engine.dialect.name != "postgresql"
    ):
        raise RuntimeError("Production requires a PostgreSQL database and HTTPS APP_ORIGIN.")
    if engine.dialect.name == "sqlite" and not PRODUCTION:
        Base.metadata.create_all(engine)
    with SessionLocal() as s:
        if PRODUCTION:
            from core import User
            from sqlalchemy import select

            if s.scalar(select(User.id).where(User.email.endswith("@demo.example.org")).limit(1)):
                raise RuntimeError("Demo accounts exist in the production database.")
        seed_bank(s)
    yield


app = FastAPI(
    title="InterviewIQ",
    version="1.0.0",
    lifespan=lifespan,
    telemetry={"logs": False, "tracing": False, "metrics": False},
)
for module in (auth, analytics, institution, practice, interviews, gemini_practice):
    app.include_router(module.router, prefix="/api/v1")
    app.include_router(module.router, prefix="/api", include_in_schema=False)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    # Default validation bodies can echo a submitted password, resume or answer.
    return JSONResponse(
        {"detail": [{"loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]}, status_code=422
    )


def record_usage(error):
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert

    with SessionLocal() as s:
        insert = pg_insert if engine.dialect.name == "postgresql" else sqlite_insert
        stmt = insert(DailyUsage).values(
            day=now().date().isoformat(), requests=1, errors=int(error)
        )
        s.execute(
            stmt.on_conflict_do_update(
                index_elements=["day"],
                set_={
                    "requests": DailyUsage.requests + 1,
                    "errors": DailyUsage.errors + int(error),
                },
            )
        )
        s.commit()


@app.middleware("http")
async def security(request: Request, call_next):
    origin = os.getenv("APP_ORIGIN", "http://localhost:3000").rstrip("/")
    if request.method not in ("GET", "HEAD", "OPTIONS") and (
        request.headers.get("sec-fetch-site") == "cross-site"
        or (request.headers.get("origin") and request.headers["origin"] != origin)
    ):
        return JSONResponse({"detail": "Request origin does not match this application."}, 403)
    failed = True
    try:
        response = await call_next(request)
        failed = response.status_code >= 500
    finally:
        if request.url.path.startswith("/api/") and request.url.path != "/api/health":
            try:
                await run_in_threadpool(record_usage, failed)
            except Exception:
                # An unavailable metrics store must not mask the original HTTP outcome.
                pass
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin",
        }
    )
    return response


@app.get("/api/health", include_in_schema=False)
@app.get("/api/v1/health")
@app.get("/api/v1/ready")
def health():
    with SessionLocal() as s:
        s.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/api/v1/providers")
def providers():
    return {
        "assessment": "configured" if os.getenv("OPENAI_API_KEY") else "DEMO",
        "transcription": "configured" if os.getenv("OPENAI_API_KEY") else "UNAVAILABLE",
        "code_execution": "configured" if os.getenv("JUDGE0_URL") else "UNAVAILABLE",
    }


app.add_middleware(BodyLimit)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("APP_ORIGIN", "http://localhost:3000")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "PUT"],
    allow_headers=["Content-Type", "Idempotency-Key"],
)
