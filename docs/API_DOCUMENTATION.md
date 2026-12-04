# REST API

The canonical base is `/api/v1`. The local dashboard also supports compatible `/api` aliases. Start the API, open `http://localhost:8000/docs` for the interactive schema or retrieve `/openapi.json`. POST, PATCH and PUT requests use JSON unless marked multipart. Browser requests carry the HttpOnly iq_session cookie automatically.

| Group | Representative routes and input | Result |
|---|---|---|
| Account | POST auth/register {name,email,password}, auth/login {email,password}, auth/logout, auth/forgot {email}, auth/reset {token,password}, auth/password {current_password,password} | Profile, session cookie or acknowledgment |
| Profile | GET/PATCH profile; DELETE profile with {password} | Current account only |
| Resume | POST resumes (multipart file, optional ai_assist); GET resumes, resumes/{id}/report; DELETE resumes/{id} | Private version, normalized sections, evidence and PDF |
| Job | POST jobs {description,resume_id,title?,semantic?} or jobs/upload (multipart file,resume_id); GET jobs | Document coverage, matched and missing requirements |
| Questions | GET questions?role=&category=&difficulty=&q= | Bank records ordered or ranked by query |
| Interviews | POST interviews; GET interviews and interviews/{id}; POST interviews/{id}/answers, /finish, /abandon; GET interviews/{id}/report | Current question, stored turns, feedback, score or PDF |
| Voice | POST voice (multipart file and duration_seconds) | Transcript and duration-based speech metrics |
| Practice | GET coding/problems?q=&difficulty=; POST coding/submissions {problem_id,language,code,ai_review?}; GET coding/submissions and coding/submissions/{id}/report | Execution availability, test outcomes and report |
| Progress | GET dashboard, roadmap?days=7 or 30; PATCH roadmap/{id} {completed}; POST roadmap/wording | Practice indicators, tasks and completion |
| Teaching | GET faculty; POST faculty/assignments {cohort_id,title,category,difficulty,deadline,question_ids?}; GET faculty/export/{id}; POST assignments/{id}/start | Cohort-scoped result or CSV, student-owned interview |
| Administration | GET admin; PATCH admin/users/{id}, admin/settings; POST/PUT admin/cohorts and admin/questions; DELETE admin/questions/{id} | Role, roster, bank edits and system state |
| Operations | GET health, ready, providers | Connectivity and provider configuration |

A minimal interview request is `{"role":"Python Developer","type":"Technical","difficulty":"Beginner","count":2,"duration":10,"source":"Question bank","mode":"Text","allow_ai":false}`. Submit `{"question_id":"<current.id>","answer":"<your explanation>"}` to the answer endpoint. The server persists evaluation and the next question together. After a refresh, GET the interview by ID. A stale question ID returns 409. OpenAPI lists field constraints.

Invalid credentials return 401, role checks 403, inaccessible private records 404, invalid configurations 422, throttled requests 429 and unavailable external capabilities 503. The readiness percentage is a practice summary. A missing score is serialized as null. Resume, job and submission histories accept limit (1–200) and offset. Versioned PDF and CSV requests return binary downloads.

GET jobs/{id}/report returns a PDF. Document uploads, job matching and coding submissions accept an optional Idempotency-Key header. Repeating the same key and payload returns the previous record. Reusing it for a different payload returns 409. Interview answers require the active question ID, and concurrent edits use optimistic version checks. Interview history and question search accept limit and offset.
