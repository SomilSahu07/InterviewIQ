# Interview engine and evaluation

The API seeds 76 original questions across 15 topics on first startup. Each record contains a role list, difficulty, reference explanation, expected concepts and rubric. The question bank can be edited through the administrator tools. A seed marker preserves edits and deletions across restarts.

## Progression and retrieval

Starting a session snapshots its configuration and the student's selected evidence. The server sends one current question and records the answer, submission time, elapsed response time and feedback before exposing the next question. Optimistic version checking rejects simultaneous stale submissions. The deadline is enforced on the server. A session ends at the selected count, on manual completion, at expiry or when its restricted evidence pool runs out. Abandoning preserves the practice history.

The selector first filters by role, interview type, assigned question IDs and previous questions. Scores below 45 lower the target difficulty by one level. Scores of at least 75 raise it by one. On scores below 50 with a missing concept, a single clarification quotes the answer and asks about the gap. When available, a structured AI follow-up must cite a verified excerpt, ask a single question and differ from previous prompts. The local fallback uses the concept gap and a literal excerpt. Fixed faculty assessment sets keep their selected questions. Every third non-clarification turn can explore an unused category. Earlier gaps from the latest completed session for the same role inform the next session.

Each retrieved chunk consists of one question, its concepts, category and curated explanation. SQLite ranks by TF-IDF. PostgreSQL combines full-text search and TF-IDF. With compatible stored embeddings and provider access, PostgreSQL also ranks by pgvector cosine distance. Reciprocal Rank Fusion adds `1 / (60 + rank)` from each ranking. The selected question records its original ID and retrieval method. The evaluator receives that question and its reference as context. [pgvector SQLAlchemy integration](https://github.com/pgvector/pgvector-python#sqlalchemy)

To enable semantic retrieval, migrate a PostgreSQL instance with pgvector available, start the API once to populate the bank, configure `OPENAI_API_KEY`, then run the following from the repository root. This operator command sends the question bank to OpenAI and uses the configured account's allowance. Re-run it after changing the model or the bank. The default model is `text-embedding-3-small`. An override through `OPENAI_EMBEDDING_MODEL` must support 1,536-dimensional outputs.

```sh
PYTHONPATH=apps/api .venv/bin/python apps/api/manage.py index-bank
```

## Assessment and data use

`allow_ai` on interview creation enables OpenAI assessment for that session and semantic retrieval of adaptive search terms when available. The Responses API receives the current question, reference, answer and up to three preceding questions with short answer excerpts. Structured output must match the rubric's exact dimension names, have scores in range, contain literal evidence from the current answer, and report a completed response. A refusal, failed request, incomplete output or invalid quote triggers the explicitly labeled local DEMO result. Results retain the model, timestamp, weights, prompt version, rubric version and confidence. [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

| Rubric | Weighted dimensions |
| --- | --- |
| Technical | Correctness 35%, concept coverage 25%, relevance 15%, explanation 15%, examples 10% |
| Behavioral | Situation 15%, task 15%, action 30%, result 20%, relevance 10%, structure 10% |
| HR | Relevance 25%, specificity 25%, self-awareness 20%, structure 15%, communication 15% |

The deterministic total is the sum of each validated dimension times its weight divided by 100. The local baseline measures lexical overlap, reasoning markers and specific example cues. A well-reasoned paraphrase can score poorly and repeated keywords can inflate the result. Local confidence is always low. Practice results require human review for consequential decisions.

Audio upload explicitly sends a recording to the OpenAI transcription endpoint. The API keeps the bytes only for the duration of the request, and stores the submitted transcript and derived metrics with the interview answer. Set `OPENAI_TRANSCRIPTION_MODEL` to override `gpt-4o-mini-transcribe`. WPM uses transcript word count divided by the browser-measured recording duration in minutes. The report includes filler counts, repeated two-word phrases and sentences over 35 words. Transcription edits affect those estimates. Pause frequency stays unavailable without reliable timestamp evidence. [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)

## Reproducing the evaluation

```sh
.venv/bin/python scripts/evaluate_interviews.py
.venv/bin/python -m pytest tests/test_interviews.py
```

The synthetic evaluation fixture has ten query relevance judgments and seven ordered answer pairs. The offline run produced an MRR of 0.858, recall@5 of 1.000 and nDCG@5 of 0.893. The local rubric ranked all seven stronger answers above their weaker alternatives. These small author-labeled fixtures exercise known behaviors and are insufficient to estimate real-student accuracy, calibration or fairness.

After configuring and indexing a PostgreSQL database, an operator may pass `--live` to compare hybrid and baseline retrieval and structured model assessment on the same synthetic fixtures. This sends test data to OpenAI and can incur provider charges. The script marks offline comparisons unavailable and rejects a live comparison when a service falls back. No live model benchmark is included.

## Provider-generated wording

For AI-enabled sessions, the structured question generator requests a single grounded variant of the retrieved question. It accepts the variant only when the supplied quote appears in both the source and the question, and rejects duplicates. The server retains the selected rubric, concepts, difficulty, source IDs and reference explanation. Failed validation preserves the original curated question. Assigned question sets always use the specified prompts.

The roadmap supports an explicit provider wording request through `POST /api/roadmap/wording?days=7` or `days=30`. It sends only activity IDs, current activity text, topic and time budget. The API validates all returned IDs and topic names before replacing the activity instructions. Priority, time budget, completion, evidence-derived reason and practice order remain deterministic. The normal roadmap read uses local instructions.
