# Scope and limitations

- Local DEMO scores use reference terms and structural cues. A technically incorrect answer can match keywords. Only human review can verify reasoning. Assigned assessments use the local rubric for consistent processing, and the same reference bank is available for study.
- A question count is an upper bound. A session can end early at its time limit or after exhausting the filtered source. Assigned attempts are single-use and must finish before the deadline to count.
- Job coverage includes recognized requirements only. The dictionary and heading patterns favor English technical resumes. Scanned PDFs require OCR before uploading. Version history preserves earlier documents and evidence snapshots.
- PostgreSQL hybrid search requires an explicitly indexed bank and working embedding provider for the semantic branch. Unconfigured installations use lexical methods. SQLite provides local development storage.
- Interview draft text is scoped to the browser tab. Submitted answers persist in the database. Raw recordings remain transient and reload discards them. Browser timings and transcript-based speech metrics are approximate.
- Study ranking is heuristic. AI wording is requested separately and shown for the current view. Completed activities use content-derived keys, so a changed task can reset its completion indicator.
- Profile fields, role and assessment snapshots are deliberately grouped. The ERD documents the JSON columns and their trade-offs. The UI loads recent records; paginated APIs can access older records. Large cohorts and long histories require further load testing.
- Reader-facing UI uses a light theme with a dark interview panel and code editor. Browser testing covers Chromium. Report fonts have limited international-script support.
- External OpenAI, Judge0, Azure Blob and SMTP integrations require operator configuration and separate live verification. The server requests runner limits and relies on the sandbox operator to enforce isolation.
- Development password reset uses private files. Expired mail and backups require a retention policy. Production requires HTTPS, an exact browser origin and PostgreSQL. Protect logs, secrets and the development account directory.
- Example labels and latency runs are synthetic. No independent human-rating study, employment prediction, formal security audit or large-cohort trial has been conducted.
