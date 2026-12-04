# InterviewIQ

AI-powered interview preparation and placement readiness for engineering students. Follow the evidence from a resume, through a job comparison and adaptive interview, into a study plan. Faculty and placement officers can assign question sets and review cohort-scoped results.

## Start locally

For this installed Mac workspace run `./scripts/start-local.sh` to restart the app with its private development database. For a fresh clone use the Compose instructions below.

Install Docker with Compose v2. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` to a URL-safe random value. From the repository root run:

```sh
docker compose up --build
```

Open [localhost:3000](http://localhost:3000) and register, or create development accounts with `docker compose exec api python manage.py seed-demo`. Credentials are generated individually under `.data/demo` inside the API container. The [setup guide](docs/LOCAL_SETUP.md) covers native Python/Node startup, private demo passwords, admin bootstrap and provider configuration.

## Implementation

| Location | Responsibility |
|---|---|
| `apps/web` | Next.js App Router, TypeScript, React, Tailwind, local fonts, Monaco, browser recording and interactive progress charts |
| `apps/api` | FastAPI modular monolith, session authentication, rubric evaluation, document parsing, recommendation logic, Judge0 adapter, private storage and PDF reports |
| `apps/api/migrations` | Alembic schema for PostgreSQL with pgvector and the local SQLite profile |
| `scripts`, `tests`, `apps/web/tests` | Reproducible synthetic evaluations, real database integration tests, React component tests and Playwright workflows |
| `infra/azure`, `.github/workflows` | Container Apps template, CI, image checks and a manually triggered OIDC deployment workflow |

The question bank contains 76 original items. Students can use a labeled deterministic assessment baseline without a provider key. Optional OpenAI Responses, embedding and transcription services run on the server. The application calculates scores from validated dimensions, preserves quoted evidence and records provider metadata. Code execution requires an external sandbox. The browser editor and curated explanations work offline.

## Documentation

- [Project overview](docs/PROJECT_OVERVIEW.md), [system architecture](docs/SYSTEM_ARCHITECTURE.md), [database ERD](docs/DATABASE_ERD.md) and [REST API](docs/API_DOCUMENTATION.md)
- [AIML methods](docs/AIML_METHODOLOGY.md), [evaluation and human-rating protocol](docs/AI_EVALUATION.md), [interview engine](docs/interview-engine.md) and [practice integrations](docs/practice-integrations.md)
- [Testing and verification](docs/TESTING_GUIDE.md), [security](docs/SECURITY.md), [Azure deployment](docs/AZURE_DEPLOYMENT.md) and [known limitations](docs/KNOWN_LIMITATIONS.md)
- [Rebuild independently](docs/LEARN_TO_REBUILD.md), [academic report](docs/PROJECT_REPORT.md), [viva questions](docs/VIVA_QUESTIONS.md) and [eight-minute demo](docs/DEMO_SCRIPT.md)

All example ratings and evaluation fixtures are illustrative. Practice indicators have no validated relationship to employment outcomes.
