# InterviewIQ: AI-Powered Interview Preparation and Placement Readiness Platform

## Abstract

InterviewIQ assists engineering students who need to connect resume claims to interview performance. It combines resume skill extraction, weighted job matching, adaptive question retrieval, rubric-based answer assessment, isolated coding practice and evidence-ranked study plans. A modular FastAPI backend persists student-owned records, while a Next.js application presents a practice workflow and cohort-scoped faculty tools. The system can call pretrained models for embeddings, transcription and structured reasoning, and retains local alternatives with explicit mode labels. Synthetic fixture checks exercise the pipeline and reveal both strengths and limitations. Independent human judgment and a representative held-out corpus are still needed to evaluate educational validity.

## 1. Introduction and problem definition

Campus interview preparation often separates resume editing, coding exercises and spoken practice. A student may receive generic questions, lack feedback on omitted concepts and spend preparation time on topics already understood. A teacher may see attendance or a single completion mark without knowing which assigned topics need revision. The research problem is to turn heterogeneous preparation evidence into a traceable loop that selects an appropriate question, evaluates its answer, explains weaknesses and prioritizes the next activity.

The intended users are engineering students, faculty and placement officers, with institutional administration governed separately. The platform deals with practice evidence and authorized assignments. Employment decisions require evidence and validation beyond this project.

## 2. Objectives and acceptance evidence

| Objective | Design decision | Evidence to demonstrate |
| --- | --- | --- |
| Ground practice in actual documents | Store skill/project excerpts and evaluate required/preferred job skills | Upload a synthetic resume, show a matched and a missing requirement |
| Adapt to previous responses | Track an active prompt, previous scores and missing concepts | Give an incomplete answer, show the follow-up and its reason |
| Explain scoring | Fixed weights, validated dimensions and literal evidence quotations | Recalculate one displayed total by hand |
| Personalize remediation | Rank job, interview and coding gaps and persist activity completion | Compare plans before and after recording a weak response |
| Protect private evidence | Owner-scoped resources, cohort-bound assigned results and separate execution service | Attempt to view an unrelated interview and check observed coding status |
| Make experiments repeatable | Versioned source fixtures and evaluation scripts | Re-run extraction, retrieval, pair ordering, recommendation and latency checks |

## 3. Related work and design rationale

Sentence embedding research demonstrates how encoding texts independently supports semantic comparison through cosine similarity. This motivates embedding skill and question representations where exact vocabulary is insufficient. InterviewIQ offers a configurable embedding API and a dictionary/TF-IDF baseline. The original Sentence-BERT architecture provides conceptual background, and the configured embedding provider determines the actual model used. [Reimers and Gurevych, 2019](https://aclanthology.org/D19-1410/)

Reciprocal Rank Fusion combines independent ranked lists using rank positions. InterviewIQ applies this technique to lexical, PostgreSQL full-text and available vector results, keeping candidate eligibility separate from the ranker. This permits direct testing of retrieval before evaluating downstream answer quality. [Cormack, Clarke and Büttcher, 2009](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)

Retrieval-augmented generation conditions language generation on selected evidence. This project adapts the principle to short, curated question chunks, retaining each source and reference explanation. It uses a hosted generator with schema validation and does not train the end-to-end retriever/generator proposed in the research literature. [Lewis et al., 2020](https://arxiv.org/abs/2005.11401)

## 4. Methodology

The parser converts bounded PDF/DOCX content into sections and canonicalized skill evidence. Job matching weights required skills twice as heavily as preferred skills and grants partial credit to related evidence. The retriever selects role- and difficulty-compatible items. Current rubric scores influence the next difficulty and whether a clarification is appropriate. Each answer evaluation validates dimensions and evidence and calculates its total outside the model. Roadmap ranking combines weighted job gaps, repeated weak answers and unsuccessful judged coding work. Text-based speech metrics use the transcript and measured recording duration. [Formula derivations](AIML_METHODOLOGY.md)

## 5. System design and implementation

The browser sends same-origin API calls and displays persisted state. A relational database separates identity, document versions, job matches, assessment participation, coding attempts and progress checks. Interview history snapshots preserve the rubric, question and assessment evidence even if source questions change. File adapters keep original uploads outside public serving routes. Optional provider and execution adapters operate with bounded requests and report failures. [Component and sequence diagrams](SYSTEM_ARCHITECTURE.md) [Database ER diagram](DATABASE_ERD.md)

The implementation uses Python 3.12+, FastAPI, SQLAlchemy, Pydantic, Alembic, Next.js, React and TypeScript. PostgreSQL provides vector and full-text search. SQLite supports local development. A separately isolated Judge0-compatible service performs actual code execution. ReportLab produces owner-scoped PDFs. Faculty review authorized aggregate results and export summaries. Administrator controls manage roles, memberships, questions and registration.

## 6. Testing strategy

Unit tests cover deterministic scores, rank fusion, skill normalization, deadline handling and targeted follow-ups. API integration tests exercise actual sessions, database persistence, restricted faculty views, assignment completion and profile lifecycle. Provider mocks exercise valid and malformed structured assessments and service unavailability. Tests distinguish successful execution from a disabled runner. Use the repository's testing guide and CI definitions for the current commands and coverage. Timing and provider behavior also require deployment-specific validation.

## 7. Experiments and observed results

The eight illustrative extraction cases give literal matching micro F1 0.636 and normalized matching 1.000. The eight requirement pairs give 0.750 local classification accuracy. Ten retrieval queries yield P@5 0.220, R@5 1.000 and MRR 0.858. On seven synthetic answer pairs the local rubric orders all pairs as intended. On six synthetic recommendation profiles the selected top topic is labeled relevant in all six. The local benchmark reports warm sequential ASGI latency using one synthetic learner. Exact timings, fixture limitations and reproduction commands appear in the [evaluation record](AI_EVALUATION.md).

These tests demonstrate internal behavior. The sample is small, authored with knowledge of the implementation, and includes no independently rated learner transcripts. The repository provides a calculator for MAE and Spearman correlation. A human-agreement result requires genuinely collected labels. Pilot labels must not be represented as final measurements.

### Results template for an independent study

| Field to record | Required content |
| --- | --- |
| Corpus and split | Consent basis, anonymization, learner count, answer count, rubric/role distribution, train/calibration/test separation |
| Method configuration | Commit ID, model IDs, provider modes, threshold, weights, optical/text extraction policy, retrieval K |
| Baselines | Literal skills, normalized dictionary, TF-IDF, local answer indicators and job-only recommendation priorities |
| Human protocol | Independent rater qualifications, frozen anchors, calibration sample, initial disagreement and adjudication procedure |
| Outcomes | Extraction P/R/F1, matching confusion matrix, P@K/R@K/MRR, answer MAE/Spearman, recommendation relevance, latency distributions |
| Missingness and uncertainty | Refusals, unscored answers, unavailable providers, sample size, confidence intervals, difficult examples and cohort effects |

## 8. Limitations, ethics and future scope

No OCR is provided. Rule-based heading and skill coverage depends on vocabulary and layout. Lexical scoring can reward repeated terms and penalize sound paraphrases. A generated explanation can appear fluent despite factual errors. Human review is needed for high-stakes judgments. Scores derived from different difficulty levels and source modes are only broadly comparable. Monitor the effect of language and transcription errors on feedback. Faculty access is restricted to assigned assessment outcomes. Monitor consent, retention, administrative actions and the security of any external runner.

A useful next study would gather independently scored, de-identified answers across roles, compare dictionary, embedding and hybrid variants, and examine discrepancies by question type. A controlled longitudinal evaluation could test whether students improve on unseen questions after following recommendations. Dashboard profiling at realistic cohort sizes, OCR with evidence confidence and richer instructor-designed rubrics are additional extensions.

## 9. Conclusion

The system integrates a repeatable preparation cycle in which source evidence, question choice, rubric score and study recommendation can each be inspected. Its strongest demonstrated result is an executable, explainable workflow with reproducible fixture tests. Measuring learning outcomes and scoring validity remains a separate empirical task.
