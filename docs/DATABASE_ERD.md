# Database entities and relationships

PostgreSQL is the deployment database. SQLite exercises the same ORM entities in development. The PostgreSQL migration enables pgvector and maps the question embedding to a 1,536-dimensional vector. The SQLite mapping uses JSON for portability.

```mermaid
erDiagram
  USERS ||--o{ AUTH_TICKETS : receives
  USERS ||--o{ REQUEST_KEYS : claims
  USERS ||--o{ RESUMES : owns
  USERS ||--o{ JOB_MATCHES : owns
  RESUMES ||--o{ JOB_MATCHES : supports
  USERS ||--o{ INTERVIEWS : practices
  USERS ||--o{ CODING_SUBMISSIONS : submits
  USERS ||--o{ ROADMAP_CHECKS : checks
  USERS ||--o{ COHORTS : teaches
  USERS ||--o{ MEMBERSHIPS : joins
  COHORTS ||--o{ MEMBERSHIPS : enrolls
  COHORTS ||--o{ ASSIGNMENTS : receives
  ASSIGNMENTS ||--o{ ASSIGNED_ATTEMPTS : produces
  USERS ||--o{ ASSIGNED_ATTEMPTS : starts
  INTERVIEWS ||--o| ASSIGNED_ATTEMPTS : fulfills
  USERS o|--o{ AUDIT_LOGS : performs
```

## Catalog

| Entity | Key and important fields | Design purpose |
| --- | --- | --- |
| users | Integer ID, unique email, password hash, role, display name, target role | A profile and one access role belong to each account |
| auth_tickets | Token digest PK, indexed user FK, purpose, expiry | Login and reset tickets have separate purposes and expiring opaque credentials |
| request_keys | Composite owner/scope/token digest PK, payload fingerprint, result ID | Replays a completed request for the same payload and rejects mismatched reuse |
| auth_limits | Bucket key PK, hits, expiry | Counts recent authentication attempts |
| resumes | ID, user FK, storage key, filename, analysis JSON, creation time | One row per version and a private object key for the original file |
| job_matches | ID, user FK, resume FK, title, description, analysis JSON | Ties a match to the exact resume version used |
| questions | ID, category index, roles, difficulty, rubric, prompt, concepts, reference, embedding and embedding model | Editable retrieval corpus with a coherent model-version context |
| bank_seeds | Version PK | Seeds once while preserving editorial changes |
| interviews | ID, indexed user FK, role, type, status, version, config/current/history JSON, score, timestamps | Saves one active turn plus the assessment trail and the next state atomically |
| coding_submissions | ID, indexed owner FK, problem ID, code, language, runner status, results, review | Retains real test-case outcomes separately from static review |
| roadmap_checks | Composite PK of user and activity key, completed | Retains completion against stable content-derived activity identifiers |
| cohorts and memberships | Cohort ID and faculty FK, composite membership PK of cohort and student | Represents a many-to-many enrollment independently of faculty ownership |
| assignments | ID, cohort FK, title, category, difficulty, deadline, question IDs | Defines the curriculum snapshot for one assigned exercise |
| assigned_attempts | Composite PK of assignment and student, unique interview FK | Enforces at most one assigned interview per student and assignment |
| settings and daily_usage | Singleton configuration, date PK and two counters | Controls registration and counts requests/server errors by UTC date |
| audit_logs | ID, optional actor FK, timestamp, resource and action | Stores administrative event metadata without full document or request bodies |

## Normalization decisions

Rows separate entities with independent ownership or lifetimes. An organization's question set, a learner's assigned attempt and an interview have different identities and access checks. Interview questions and their evaluations are copied into turn history so later question edits cannot rewrite past feedback. Resume analysis sections, canonical skills and excerpts are versioned together. This project uses JSON snapshots for those bounded aggregates rather than a separate row per token, skill mention or rubric dimension. The cost is scanning and rewriting larger interview rows, particularly for cross-user analytics. A larger research dataset could extract immutable turn and dimension tables keyed by interview and question.

The skill dictionary and original coding exercises live in versioned source code. Generated roadmap content is recomputed from evidence while completion is stored. The current role list lives in application validation and the role column on users. Question IDs in an assignment and history source IDs are logical references inside JSON. Administrative edits guard questions used by open assessments. SQL foreign keys enforce ownership links among rows and cascade deletes for associated private records. Blob cleanup requires storage adapter operations as well as relational deletion. Audit actor references can become null after account deletion.

Use Alembic to create a fresh PostgreSQL schema and to upgrade an existing deployment. Schema generation from ORM metadata is limited to the SQLite development path. Persist UTC and convert to an explicit local time in the UI. Owner and question-category indexes support common lookups. A tiny bank can use exact vector distance without approximate indexing. Benchmark query plans, memory, recall and index build costs before adding approximate nearest-neighbor indexes. [Migration sources](../apps/api/migrations/versions)
