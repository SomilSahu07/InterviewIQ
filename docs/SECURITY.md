# Security and privacy

Students supply documents, recordings, free text and executable source. The web tier forwards same-origin requests to the API. The API authorizes each private record against the authenticated subject. Faculty may read names, completion and practice scores of students on assigned assessments in their own cohorts. A faculty role alone grants no access to a student's resume, recordings, private interviews or submissions.

| Threat | Implemented control | Operational dependency |
|---|---|---|
| Credential theft and replay | Argon2id, random 320-bit tickets stored as SHA-256 digests, 12-hour sessions, single-use 20-minute reset codes, revocation after password or role changes | TLS, private database and private email delivery |
| Forged browser writes | Origin and Fetch Metadata checks, SameSite=Lax HttpOnly session cookie, narrow CORS allowlist, Secure cookie in production | Configure the browser origin exactly |
| Cross-student data access | Ownership filters and foreign keys; cohort ownership and membership checks; private generated file names | Enforce disk and Blob service permissions |
| Oversized or disguised files | Streaming byte budget, extension and declared type checks, bounded PDF/DOCX extraction and DOCX archive expansion checks | Limit connections and upload throughput at ingress |
| Prompt injection | Treat content as data, use predefined schemas, validate dimensions and quotes, compute weighted totals server-side | Generated educational advice still needs human judgment |
| Malicious submitted code | API sends submissions to the configured Judge0 service; runner disabled by default | Operate patched, dedicated isolated workers with no egress, bounded execution and no host mounts |
| Sensitive logs | Sanitized validation responses, no access logs in container command, aggregate request/error counts, transactional staff audit events | Disable payload capture in proxies and monitoring |
| External processing | Per-operation opt-in for documents, interviews, job matching and code review; user-initiated audio transcription | Disclose provider policies and obtain institutional approval |

The server holds audio only during request processing. Transcripts saved as interview answers belong to the student. Deleting a resume removes its private object and cascades its stored job matches. Account deletion removes owned records and files. Prior interview evidence snapshots persist until account deletion. Apply an explicit institutional retention period to backups, expired reset emails and old development accounts. A restored backup may contain previously deleted records.

Operators should configure synchronous SMTP and runner timeouts, verify storage isolation and backups, test deletion, restrict migration credentials, cap upstream costs and monitor failed requests before accepting real student data. Using one development proxy can group login attempts into a common rate-limit bucket. Do not trust arbitrary forwarded addresses to work around that limitation.
