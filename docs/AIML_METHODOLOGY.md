# AIML methodology

InterviewIQ combines lexical NLP, numerical retrieval, deterministic decision rules and optional pretrained model inference. The application performs no model training. Its research contribution is an integrated assessment loop with inspectable inputs, intermediate decisions, feedback and evaluation fixtures.

## 1. Resume NLP and evidence extraction

PyMuPDF and python-docx decode the input format. Text normalization preserves meaningful lines and punctuation in terms such as C++. Section-heading aliases collect education, project, experience, certification and achievement excerpts. A canonical skill dictionary applies token-aware patterns and synonym normalization. A skill entry retains its source line so a student can check why it was included. Direct lexical matches indicate named evidence. They do not certify proficiency. Scanned PDFs without extractable text produce an explicit error.

Five observable signals contribute equally to resume completeness. A missing section prompts an editing suggestion. Action wording, measurable outcomes, repeated words and long descriptions produce local writing feedback. Optional structured extraction can propose additional section excerpts. The backend admits an excerpt only when it occurs in the submitted document. The interview generator can use these project and skill excerpts as its question context.

## 2. Semantic matching

An embedding model converts text to a real-valued vector. For nonzero vectors, cosine similarity is the dot product divided by the product of the Euclidean norms.

```text
cos(a,b) = Σ(aᵢbᵢ) / (√Σaᵢ² × √Σbᵢ²)
```

For example, (1, 2) and (2, 4) have cosine 1 because their directions agree. An embedding model learns representations from large corpora. Similar directions can reflect related meaning, including a relationship weaker than proficiency in the exact skill. The project therefore awards only partial credit for sufficiently similar source evidence.

The job parser separates required and preferred clauses and maps named skills into canonical requirements. A required item gets weight 2, a preferred item gets 1. For requirement i, credit cᵢ is 1 for an exact canonical mention, 0.5 for related-tool evidence or a semantic match above threshold and 0 otherwise. The default cosine threshold is 0.78. It is configurable and needs tuning on relevant institution-labeled pairs.

```text
coverage = 100 × Σ(wᵢ cᵢ) / Σwᵢ
```

For required Python (exact), required SQL (partial), preferred Docker (missing), coverage is 100 × (2 + 1 + 0) / 5 = 60. No recognized requirements yields a null score. Extraction recall determines which requirements enter the denominator, a key source of optimistic scores.

## 3. Retrieval and generation

One chunk represents one question with category, reference and concepts. Local retrieval uses sublinear term frequency and smoothed inverse document frequency. For token t and document d with count f greater than zero:

```text
weight(t,d) = (1 + ln f) × (1 + ln[(N+1)/(df(t)+1)])
rank score = dot(weighted query, weighted document) / document norm
```

The query norm is constant when ranking documents for a single query. PostgreSQL adds a full-text ranking and, with indexed embeddings from the configured model, cosine-distance ranking. Eligible candidates satisfy role, category, rubric, exclusion and difficulty constraints before scoring. Each contributing list adds 1/(60 + one-based rank) for a document. Reciprocal Rank Fusion allows incompatible raw score scales to contribute to a single ranking. [Cormack, Clarke and Büttcher, 2009](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)

The retrieved chunk provides an immutable source ID, reference explanation and rubric. Opt-in generated variants must supply a verbatim grounding excerpt. The evaluator receives the grounded prompt, concepts, reference and relevant turn context. Semantic retrieval can match wording that shares few tokens. A related phrase can also retrieve a question about the wrong concept. The fixture evaluation therefore treats retrieval as a separately testable component. [Reimers and Gurevych, 2019](https://aclanthology.org/D19-1410/)

## 4. Adaptive interview progression

1. Snapshot the selected source evidence and starting configuration.
2. Filter unseen bank questions or select an unused resume/job prompt. Prefer the target difficulty, then choose a nearby available level if necessary.
3. Ask one question. Save a timestamp and source information.
4. Validate the submitted current question ID, owner and deadline. Evaluate the answer.
5. Move the target difficulty down one level for scores below 45, up one level for scores at least 75, otherwise maintain it. Clamp to the three supported levels.
6. When a score below 50 has a concept gap, allow one clarification quoting the previous answer. Then explore another question. Fixed faculty assessments preserve the specified questions.
7. Atomically save the turn, new state and practice mean. Stop on count, deadline, exhausted evidence or explicit finish/abandon.

This adaptation is a transparent policy. Earlier poor performance can reflect a noisy assessment, so a lowered difficulty should be read as a practice choice.

## 5. Answer evaluation

Each question references a technical, behavioral or HR rubric. A provider returns an explicit vector of dimension scores from 0 to 100, evidence excerpts, strengths, gaps and an improved answer. The server checks names, range, uniqueness, output completion and literal quotes. For weights summing to 100, the score is Σ(wᵢsᵢ)/100. Technical scores of 80, 60, 90, 70 and 50 under weights 35, 25, 15, 15 and 10 yield 72.0.

Local DEMO assessment uses lexical coverage, reasoning markers and example cues with low confidence. It cannot establish factual correctness. Providers can make semantic judgments but can also mistake fluent errors for strong answers. Preserving the model, versions, timestamp, dimensions, quotes and provider mode makes both kinds of feedback inspectable. Compare dimensions against independent raters before drawing conclusions about agreement.

## 6. Recommendation and readiness

Priority combines three signals by topic. A missing required job skill adds 4 and a missing preferred skill adds 2. Partial evidence halves that contribution. For topics whose last three answer scores average below 80, each contributes (100 − score)/50 multiplied by 1.2, 1.0 or 0.8 for Beginner, Intermediate or Advanced. A rising recent score reduces the accumulated topic priority by a factor of 0.85. Each unsuccessful judged submission among the latest three adds 2. Ties break by topic name.

The planner cycles through ordered topics, rotating writing, revising and speaking activities. Each entry has its reason, practice duration, day, week, stable key and check state. Optional model wording can change the wording of an activity only after ID and topic validation. The dashboard's readiness indicator averages available interview mean, judged coding accuracy and resume completeness. Missing evidence is excluded. This formula gives equal weight to the available components and has no demonstrated placement-prediction validity.

## 7. Speech metrics

A user records audio and may replay, discard or explicitly transcribe it. Approximate words per minute equals 60 × transcript word count / recording seconds. For 90 words in 45 seconds the estimate is 120 WPM. The API counts named fillers, repeated bigrams and sentences over 35 words. Filler counts depend on transcription quality. A word can have a legitimate semantic use even if it is on the filler list. No biometric inference runs. Pause frequency remains unavailable without reliable timestamps.

See [evaluation procedures](AI_EVALUATION.md), [interview integration details](interview-engine.md) and [document and coding integration details](practice-integrations.md).
