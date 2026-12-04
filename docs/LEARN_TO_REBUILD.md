# Rebuilding InterviewIQ independently

Build a complete vertical slice first. A student should be able to sign in, answer one stored question, see a score breakdown and return to it after a refresh. Once you can trace that request from browser to database and back, add documents, retrieval, voice, recommendations and institutional workflows.

## What to learn and why

| Tool or technique | Why this project uses it | First exercise |
| --- | --- | --- |
| Next.js App Router, React and TypeScript | Reusable screens, routing and typed interactive forms | Render a question from a JSON object and collect a text answer |
| Tailwind/CSS and accessible controls | Consistent layout and keyboard-usable forms | Label a field, show an error, restore focus and test narrow widths |
| FastAPI and Pydantic | Declare HTTP contracts, validate inputs and expose OpenAPI | Reject an empty answer and an unknown difficulty |
| SQLAlchemy and Alembic | Transactions, owner-scoped queries and reproducible schema changes | Add one table, apply the migration, insert and retrieve a row |
| PostgreSQL and pgvector | Relational integrity plus vector search close to question metadata | Compare exact lexical and cosine rankings for the same candidates |
| PyMuPDF and python-docx | Parse document structures before applying NLP | Extract the lines of your own synthetic text PDF and DOCX |
| OpenAI Python SDK | Typed model output, embeddings and transcription | Mock a completed response, refusal and timeout before using a key |
| Monaco and Judge0 | Code editing in the browser and isolated execution at a separate service | Return an unavailable runner state first, then test a genuine worker |
| Docker, GitHub Actions and Azure | Reproducible services, automated validation and deployable infrastructure | Start a clean database volume and rebuild the schema from migrations |

## 1. Create the workspace and first endpoints

Use `apps/api` for Python and `apps/web` for the browser. Start with an API health route that checks database connectivity. Build a Next.js page that fetches it and renders loading, success and failure. The browser requests a relative API path on the web origin. A server-side rewrite forwards it to FastAPI. This keeps the login cookie on one origin and puts secrets only in server configuration.

For example, a practice form sends JSON containing a question ID and answer. The backend compares that ID to the one currently active, writes the result and returns updated history. The frontend should render that saved history when it loads. Keep per-form text and recording preview in component state while the durable session belongs to the API.

## 2. Model ownership before adding features

Draw users, auth tickets, interviews, questions, resumes, job matches, cohorts, memberships, assignments and attempts on paper. Mark who owns each private record, which rows are shared reference data and which relationships need a uniqueness constraint. Store `user_id` on private rows and filter by both record ID and signed-in user ID. Test the same resource with a second account.

A question has editable text and concepts. A turn snapshot captures the exact question, expected concepts, rubric, answer and evaluation used that day. This explains how yesterday's report can remain readable after an administrator edits the bank. Use a version column for a current interview state update so two tabs cannot each commit an answer to the same turn. Inspect [the ERD](DATABASE_ERD.md) beside `apps/api/migrations/versions`.

## 3. Add authentication and roles

Hash passwords with Argon2id. Generate random session tokens, store their digests and expiries in `auth_tickets`, and place the raw token in an HttpOnly session cookie. On every protected request, hash the received token, retrieve the unexpired login ticket, then load its user. Logout revokes the ticket. Reset tickets use a different purpose and expire. Keep reset delivery separate, with a private outbox in development and SMTP when configured.

Add a role guard before faculty/admin handlers and enforce the cohort relationship inside the query. A teacher reading an assignment needs the relevant cohort ownership. A public registration payload must never choose a privileged role. At this milestone, test registration, password reset, expiration, cross-user report access and faculty access from a student login.

## 4. Implement the document pipeline

Generate a synthetic resume with a clearly labeled project line, such as “Built a PostgreSQL-backed inventory tracker and measured median query time.” Decode its PDF or DOCX, normalize whitespace, preserve project headings and match canonical skill aliases. Keep each matched phrase plus its original sentence. A parser should return an explicit limitation for scanned or empty content. Store original uploads outside publicly served paths under random keys.

For jobs, extract named required and preferred skills, then implement this algorithm on paper and in `resume_nlp.py`:

```text
for requirement in recognized_requirements:
    weight = 2 when required, otherwise 1
    credit = 1 for direct evidence, 0.5 for partial evidence, else 0
    save requirement, evidence, reason, weight and credit
return 100 * sum(weight * credit) / sum(weight)
```

Test an empty denominator, an alias, a related skill and a missing skill. Optional AI extraction should retain only excerpts whose text can be found in the submitted document. A job requiring SQL and a resume mentioning PostgreSQL illustrate why a related match may need human confirmation.

## 5. Build questions and retrieval in stages

Write a meaningful prompt, several expected concepts, a reference explanation, a difficulty and applicable roles for each question. Start with `bank.py`. Combine the question, category, concepts and reference into one document. Tokenize the query and rank by TF-IDF. Inspect the top five and record which should have been relevant before changing the algorithm.

To add semantic search, submit each question chunk to the configured embedding model and store its numeric vector plus model identifier. Encode a new query in the same vector space. Cosine similarity divides the dot product by both vector lengths. With a pgvector cosine distance operator, smaller distance ranks earlier. A PostgreSQL full-text search supplies another ordering. Fuse ranks by summing 1/(60 + rank) across the lists. Filter by role and difficulty before applying the final selection. Keep the winning source ID in the turn. [Retrieval implementation](../apps/api/retrieval.py)

## 6. Implement one adaptive turn and its rubric

Create an interview row with its count, deadline, initial prompt, owner and configuration. Implement the following transition inside a transaction:

```text
load owned interview
verify IN_PROGRESS, unexpired and current question ID
evaluate answer against the stored reference and rubric
verify all dimension names, ranges and literal evidence
total = sum(dimension_score * weight) / 100
append immutable turn data
choose follow-up for a demonstrated gap, or another unseen question
if count reached: mark COMPLETED; otherwise save next prompt
commit with expected version
```

For technical weights 35/25/15/15/10, all dimensions at 70 yield 70. Changing correctness to 90 raises the total to 77. Avoid letting a language model invent that total. Include a low-confidence local rubric for development and label it. Implement graceful handling of missing credentials, refusal, malformed output and unsupported quotes. Use provider stubs in tests to exercise every validation branch. [Rubrics and provenance](interview-engine.md)

A weak answer should result in a targeted clarification like asking how an omitted transaction guard works. An earlier answer excerpt must be real. Avoid a loop that asks essentially the same clarification repeatedly. Keep faculty-assigned question sets fixed. Compare pending, completed and abandoned interviews on the dashboard.

## 7. Add voice and coding practice

Use MediaRecorder in a client component. Start a timer only after recording begins, stop media tracks on exit, expose replay and discard, and upload the recording only when the student chooses transcription. The server returns transcript and metrics. Count actual words and divide by the recording duration in minutes for approximate WPM. Allow text input throughout. A denied microphone or unavailable provider should leave the interview answerable.

Populate coding exercises and hidden test cases. The browser editor sends problem ID, selected language and source text to FastAPI. Only an isolated remote service runs it. Send the runtime limits and network restriction with the request, poll the returned token and store the received verdict. Treat compilation failure, runner outage and timeout distinctly. A static AI review can explain a possible complexity bound, but only a runner result can establish a passed case. [Runner configuration](practice-integrations.md)

## 8. Make progress computable

Start with a table of the last three scored answers per topic, job gaps and judged coding attempts. Calculate a topic weight before generating activity wording. A required missing skill adds 4, so a learner with that gap will see it even without an interview history. Increase priority after repeated weak answers. Rank by descending weight and resolve ties deterministically. Select a related question, assign a study phase and minutes, then hash the stable activity identity to store completion. [Priority function](../apps/api/analytics.py)

For practice readiness, average the available resume completeness, interview mean and coding accuracy. Leave an entirely empty record unscored. Verify this with a fresh student, a student with only an upload and another with several scored interviews. Chart historical events in date order and show the sample count alongside a mean.

## 9. Connect the main API families

Use FastAPI's `/docs` to exercise your backend while building each screen. API examples below refer to the versioned prefix `/api/v1`.

| Action | Request and result |
| --- | --- |
| Authenticate | POST `/auth/register` or `/auth/login` with credentials. The response sets a cookie. Read or PATCH `/profile`. POST `/auth/logout` revokes the session. |
| Manage reset | POST `/auth/forgot` with email, then POST `/auth/reset` with the delivered token and replacement password. |
| Analyze documents | POST multipart `/resumes` with a file, GET `/resumes` for history. POST `/jobs` with resume ID and job description or upload through `/jobs/upload`. |
| Take an interview | POST `/interviews` with role, type, source, difficulty, duration and count. GET by ID after refresh. POST `/interviews/{id}/answers` with current question ID. Finish or abandon using the corresponding subroute. |
| Transcribe | POST multipart `/voice` with audio and recording duration. Return text to the answer editor for review. |
| Code | GET `/coding/problems` to list exercises. POST `/coding/submissions` to request judging and read history from the same path. |
| Study and review | GET `/dashboard`, GET `/roadmap?days=7` and PATCH `/roadmap/{item}` to update completion. Download owner-scoped PDF endpoints on an interview, resume or coding submission. |
| Assign | GET `/faculty` for authorized cohorts and results. POST `/faculty/assignments`, then a student POSTs `/assignments/{id}/start`. Faculty export through `/faculty/export/{id}`. |
| Administer | GET `/admin`, change roles through `/admin/users/{id}`, manage cohorts and bank questions and update registration settings. |

## 10. Test, package and deploy

Use pytest for small formulas, real SQLite tables for integration, and mock only a remote provider, SMTP service or runner. Test the same endpoints with a second user's cookie. In a browser smoke test, submit one complete flow and reload midway through an interview. Run the retrieval and answer-pair evaluations, then inspect failure cases one by one. [Evaluation protocol](AI_EVALUATION.md)

Docker builds an API image from the locked Python dependencies and a web image from the npm lockfile. Compose gives services internal DNS names, starts a pgvector database and persists volumes. Run migrations before serving API requests. In GitHub Actions, use clean installs, a fresh test database, lint/type/build checks and repeatable integration tests. Avoid production secrets in pull requests.

For Azure, provide a Container Apps environment and application images, PostgreSQL Flexible Server with vector enabled, private Blob Storage and managed identities. Supply a secure PostgreSQL connection and application origin, authorize the API identity on the blob container, run the migration once, then check health, login, storage and provider configuration. GitHub OIDC gives an authorized deployment workflow time-limited Azure access. Review cost and network exposure before running any cloud provisioning. [Azure deployment guide](../infra/azure/README.md)

## Explain the contribution in your own words

A dictionary match and a state transition are deterministic software. TF-IDF is a statistical retrieval model built from corpus frequencies. A pretrained embedding service performs learned inference, then cosine similarity and RRF make its output operational. A language model generates constrained text and dimension judgments. The application validates them and computes the score. Personalization ranks measured practice gaps through an explicit policy. Show a failing paraphrase, a counterexample to keyword matching and a low-confidence answer in your viva. Being able to explain the failure often demonstrates more understanding than presenting a perfect fixture score.
