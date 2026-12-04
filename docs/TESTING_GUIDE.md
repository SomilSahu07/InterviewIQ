# Verification guide

Use an isolated test database and synthetic documents. From a Python 3.12 virtual environment at the project root run:

```sh
pip check
ruff check apps/api scripts tests
pytest -q
python scripts/evaluate_practice.py
python scripts/evaluate_interviews.py
python scripts/evaluate_academic.py --latency
```

The migration test upgrades an empty temporary database, compares ORM metadata, downgrades and upgrades again. SQLite skips the PostgreSQL-only vector test. For the full check, set DATABASE_URL and IQ_TEST_DATABASE_URL to the same **disposable** PostgreSQL URL with pgvector available. Run `alembic -c apps/api/alembic.ini upgrade head`, `alembic -c apps/api/alembic.ini check` and `pytest -q`. The platform tests exercise the real HTTP app and database. The hybrid test uses synthetic vectors and executes the PostgreSQL rank and cosine operators.

From apps/web run:

```sh
npm ci
npm run lint
npm run typecheck
npm test
npm run build
npm audit --omit=dev --audit-level=high
```

For browser checks, use an empty development database, seed demo accounts and run both local servers as in LOCAL_SETUP.md. Leave OpenAI, SMTP and Judge0 unconfigured. In apps/web run `npx playwright install chromium` and `npm run test:e2e`. Alternatively supply CHROME_PATH with a local Chrome executable. The test expects localhost:3000, the API rewrite and the private demo credentials under the repository's .data/demo. Override PLAYWRIGHT_BASE_URL and DEMO_DIR for another local instance. Staff scenarios skip when credentials are missing.

The browser tests exercise a real learner account and PDF upload, job matching, adaptive question selection, saved answers and drafts, PDF download, roadmap progress, Monaco and disabled execution. They also check mobile layout, staff assignment and CSV export, authorization, and microphone capture with Chromium's synthetic input device. Synthetic student accounts and newly created assignments are removed after the scenarios.

For a live comparison, follow the [evaluation protocol](AI_EVALUATION.md). Ordinal accuracy on fabricated pairs and a successful mock provider test cannot establish clinical, educational or hiring validity.
