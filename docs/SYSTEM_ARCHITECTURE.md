# System architecture

InterviewIQ is a modular monolith with a separate browser application. One FastAPI process handles business rules and enforces ownership, which makes a private report, uploaded resume or faculty result enforceable from every client. External code execution crosses a separate trust boundary.

```mermaid
flowchart LR
  U[Student, faculty or admin browser] --> W[Next.js App Router]
  W -->|Same-origin API proxy| A[FastAPI routers]
  A --> D[(PostgreSQL and pgvector)]
  A --> F[(Private local volume or Azure Blob)]
  A -->|Opt-in model tasks| O[OpenAI Responses, embeddings, transcription]
  A -->|Constrained execution request| J[Separate Judge0 service]
  A -->|Reset delivery| M[SMTP or private development outbox]
  A -->|Private PDF or authorized CSV| W
```

## Components and boundaries

| Component | Responsibility | Relevant source |
| --- | --- | --- |
| Next.js and React | Render public pages and authenticated tools, capture recording duration and display provider status and errors | `apps/web/app`, `apps/web/components` |
| Transport and authentication | Validate request sizes, origin and session, enforce private resource ownership and role permissions | `apps/api/main.py`, `transport.py`, `auth.py`, `core.py` |
| Document and coding practice | Parse documents, store versions, match evidence, submit to the external sandbox and render reports | `practice.py`, `practice_storage.py`, `resume_nlp.py`, `coding_practice.py` |
| Interview engine | Filter sources, retrieve questions, snapshot prompt and rubric, evaluate, persist and advance | `interviews.py`, `retrieval.py`, `bank.py`, `interview_evaluation.py`, `provider.py` |
| Institutional and student analytics | Aggregate evidence, rank study topics, track completion, assign cohort assessments | `analytics.py`, `institution.py` |
| Persistence and operations | SQLAlchemy mapping, Alembic schema history, image builds, Compose development stack and Azure templates | `apps/api/migrations`, `compose.yaml`, `infra/azure`, `.github/workflows` |

## One interview turn

```mermaid
sequenceDiagram
  actor S as Student
  participant W as Browser
  participant A as API
  participant D as Database
  participant P as Optional provider
  S->>W: Submit answer to current question
  W->>A: Session cookie, question ID, answer
  A->>D: Load owned interview and current version
  A->>A: Check deadline, state and current question ID
  opt AI enabled
    A->>P: Trusted rubric and untrusted question/answer context
    P-->>A: Structured dimension scores, quotes and candidate follow-up
  end
  A->>A: Validate evidence and compute weighted score
  A->>A: Choose clarification, new question or completion
  A->>D: Save history and next state using version check
  A-->>W: Updated score, history and current prompt
```

The transaction appends an answer and advances the prompt together. On a stale version, the API returns a conflict and the browser can reload. A stale submission cannot replace a completed answer. State survives refreshes. A racing provider request may have already run before a stale write is rejected, so this concurrency guard alone cannot guarantee zero duplicate provider cost.

## Other workflows

**Resume to job.** Multipart upload passes request and file validation. The parser reads bounded text, records extraction and version metadata, then stores the original outside the web root. A job references a particular owned resume. Each recognized requirement has an importance class, evidence, match decision and weighted contribution. Reports use that saved assessment.

**Assignment to aggregate.** A teacher selects an owned cohort and eligible question IDs. Starting an assignment binds a student to an interview in one transaction. Only completed, on-time assigned attempts contribute a score to the cohort summary. The faculty API returns those results through the assignment relation. Ad hoc interviews and source documents have separate owner checks.

**Editor to judge.** Monaco submits code and a problem ID. The API validates the language and test inputs, requests execution in a dedicated service, polls its token and records observed status, time and memory. With no configured runner, execution is unavailable. A static model review has no authority to issue a passing verdict.

## Deployment and scaling

Compose places the web service, API and PostgreSQL behind a reproducible configuration. SQLite offers an independent local and test path. Azure uses the same application boundaries with Container Apps, a private blob container, managed identity and PostgreSQL connectivity. Provisioning and live verification are operator steps. A larger deployment should profile dashboard reads and historical JSON payloads before introducing background workers, approximate vector indexes or separate services. [Azure deployment architecture](../infra/azure/README.md)
