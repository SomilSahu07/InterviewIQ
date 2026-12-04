# Run InterviewIQ locally

## Compose

Install Docker with Compose v2. From the repository root, copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` to a unique URL-safe secret. Generate one with `openssl rand -hex 24`. Keep the remaining defaults for offline practice. Use the following startup command.

```sh
docker compose up --build
```

Visit http://localhost:3000. The database volume survives restarts. The API applies Alembic migrations and seeds the question bank before the web service starts. The API and database are reachable on the internal Compose network. Use `docker compose logs --tail 100 api web` to inspect startup. The health check queries the database. View API schemas through the internal service at /openapi.json or /docs.

## Fictional development accounts

Register a personal student account in the UI or run `docker compose exec api python manage.py seed-demo`. This creates four fictional accounts with unique, installation-specific passwords, plus two faculty-owned cohorts. To view one account's email and password in your private terminal, run `docker compose exec api cat .data/demo/student.txt`. Replace student with faculty, placement_officer or admin for the other credentials. Each email is the corresponding handle followed by @demo.example.org. Do not photograph these passwords during a presentation. No shared password ships in the repository. Development mail is written to private .eml files under .data/mail. Enter the code from the most recent corresponding message on the reset screen.

For a real administrator, register an account and run `docker compose exec api python manage.py bootstrap-admin` through an authorized operator shell. Enter the account email when prompted and sign in again. Public registration grants STUDENT only.

## Restart the installed local build

From the project root run `./scripts/start-local.sh`. It migrates the private SQLite database under .data, starts the loopback API and web server, and uses the installed web build or builds it if missing. After frontend changes, run `npm run build --prefix apps/web` or use the live development server below. To seed this profile, run `DATABASE_URL=sqlite:///./.data/interviewiq.db .venv/bin/python apps/api/manage.py seed-demo`. This profile already has generated development accounts in the delivered local workspace. Fresh clones generate their own.

## Native development

Use Python 3.12 and Node.js 24 with npm. In separate terminals at the repository root:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r apps/api/requirements.lock
mkdir -p .data
export DATABASE_URL=sqlite:///./.data/interviewiq.db
alembic -c apps/api/alembic.ini upgrade head
uvicorn main:app --app-dir apps/api --port 8000 --no-access-log
```

```sh
cd apps/web
npm ci
npm run dev
```

The native default database is a SQLite file in the API process working directory. Run CLI commands from the same directory, for example `.venv/bin/python apps/api/manage.py seed-demo`. For PostgreSQL set DATABASE_URL before migrating and starting the API. The SQLite profile uses lexical retrieval. PostgreSQL adds full-text search and pgvector. Use the same APP_ORIGIN as the browser address. A 403 during form submission usually means the port or hostname differs.

## Optional services

| Variable | Purpose |
|---|---|
| DATABASE_URL | SQLAlchemy URL, including the psycopg driver for PostgreSQL |
| APP_ENV, APP_ORIGIN | Set production and the exact HTTPS browser origin for deployment |
| API_URL | Internal API base URL for the web server |
| OPENAI_API_KEY, OPENAI_MODEL | Server-only credential and Responses-capable model with Structured Outputs |
| OPENAI_EMBEDDING_MODEL | A model supporting 1,536-dimensional embeddings |
| ENABLE_SEMANTIC_MATCH, SEMANTIC_MATCH_THRESHOLD | Enable optional document embeddings and set the threshold |
| OPENAI_TRANSCRIPTION_MODEL | Model accessible to your OpenAI account for transcriptions |
| JUDGE0_URL, JUDGE0_TOKEN | Dedicated isolated runner and optional authentication |
| STORAGE_BACKEND, UPLOAD_DIR | local or azure; local private file directory |
| AZURE_STORAGE_ACCOUNT_URL, AZURE_STORAGE_CONTAINER, AZURE_CLIENT_ID | Blob endpoint, private container and user-assigned identity |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, MAIL_FROM | STARTTLS email delivery |
| MAIL_DIR, DEMO_DIR | Private local development directories |

On a configured PostgreSQL installation, explicitly run `python apps/api/manage.py index-bank` to buy embeddings for the current bank. After editing questions, reindex if semantic retrieval is desired. Confirm account model availability before enabling external processing. Check service details and safe runner setup in [practice integrations](practice-integrations.md) and [interview engine](interview-engine.md).

OpenAI model choices are configurable examples. Account owners can select models with equivalent capabilities, or remove the key to use local practice. Review [Responses structured output support](https://developers.openai.com/api/docs/guides/structured-outputs), [the text model example](https://developers.openai.com/api/docs/models/gpt-4.1-mini) and [embedding model capabilities](https://developers.openai.com/api/docs/models/text-embedding-3-small).
