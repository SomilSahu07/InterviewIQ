# AI evaluation

## Research questions

Can alias normalization recover skill mentions missed by literal matching? Does retrieval put an appropriate prompt near the top? Do scores order substantively different answers sensibly? Do priorities identify the most important weak topic? Each question has a different target label and metric. System performance and model agreement require separate experiments.

## Data and measured offline results

All checked-in examples use invented inputs and author-assigned labels. The figures below are executable fixture checks. No student recruitment, human-rating study, provider benchmark or hiring-outcome experiment was conducted.

| Task | Input and comparison | Observed result |
| --- | --- | --- |
| Skill extraction | 8 excerpts, literal canonical spelling | Micro precision 1.000, recall 0.467, F1 0.636 |
| Skill extraction | Same 8 excerpts, alias-normalized | Micro precision, recall and F1 1.000 |
| Requirement matching | 8 labeled requirement pairs, dictionary and related-skill baseline | 6/8 correct (0.750) |
| Question retrieval | 10 relevance queries, 76 curated questions, local TF-IDF | P@5 0.220, R@5 1.000, MRR 0.858, nDCG@5 0.893 |
| Answer ordering | 7 stronger/weaker synthetic answer pairs, local rubric | 7/7 ordered in labeled direction |
| Recommendation | 6 synthetic histories with designated relevant topics | Relevant top result 6/6, MRR 1.000 |
| Embedding, hybrid and live rubric comparison | Credentialed provider and indexed PostgreSQL | Unmeasured |

Only one or two questions per query were labeled relevant. Finding all of them within five results can therefore yield low precision@5 alongside perfect recall@5. Unjudged questions are treated as irrelevant by the fixture evaluator. Exhaustive multi-rater judgments would improve the study design. Several skill fixtures explicitly exercise the known dictionary aliases. Performance on them cannot establish coverage of unfamiliar terminology.

## Metrics

| Metric | Computation and interpretation |
| --- | --- |
| Micro precision, recall, F1 | Pool TP, FP and FN over excerpts. P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2PR/(P+R). |
| Precision@K and Recall@K | Number of relevant retrieved items in top K divided by K or by the total relevant count respectively. |
| MRR | Mean reciprocal first relevant rank, using zero when no relevant item is retrieved. |
| nDCG@K | Sum of binary relevance / log₂(rank+1) through K, divided by the ideal ordering's value. |
| Pairwise accuracy | Fraction of labeled stronger answers scoring strictly above their paired weaker answers. Ties count as failures. |
| MAE | Mean absolute difference between model total and the mean of the two independent raters, in score points. |
| Spearman rank correlation | Pearson correlation of average ranks, handling ties. A constant ranking yields undefined correlation. |
| Recommendation relevance@1 | Fraction of cases where the first suggested topic belongs to the designated relevant set. |

## Rubric and independent human-rating protocol

Use a single frozen rubric version for both the model and the human raters.

| Rubric | Dimension weights |
| --- | --- |
| Technical | Correctness 35, concepts 25, relevance 15, reasoning 15, examples 10 |
| Behavioral | Situation 15, task 15, action 30, result 20, relevance 10, structure 10 |
| HR | Relevance 25, specificity 25, self-awareness 20, structure 15, communication 15 |

1. Obtain appropriate institutional permission and participant consent. De-identify answers and separate the consent record. Retain only the minimum data needed for the study.
2. Sample across role, difficulty, answer length and rubric. Split by learner so a learner's answers cannot appear in calibration and final evaluation sets. Record inclusion/exclusion criteria before reviewing outcomes.
3. Give two subject-matter raters the question, accepted alternative explanations, reference concepts and dimension anchors. Use 0 for absent/incorrect evidence, 50 for partial explanation and 100 for fully supported explanation. Discuss calibration examples first. Freeze anchors before scoring held-out answers.
4. Each rater independently records dimension values and short supporting evidence without access to the model score or the other rater. Compute each total using the same weights as the API. Preserve original ratings even if a third reviewer adjudicates large disagreements.
5. Run the frozen model settings on the same answers. Preserve provider/model, prompt and rubric versions. Report the number of refusals and local fallbacks separately. Do not substitute local scores silently into a live-provider cohort.
6. Export one row per unique answer with columns `answer_id,model_score,rater_a,rater_b`. Store the actual dataset outside Git. Compare the model to the mean rater score using MAE and Spearman. Report rater disagreement, errors by rubric, and difficult examples. For repeated answers per learner, compute uncertainty intervals by resampling learners.
7. For a recommendation study, ask independent reviewers to label relevant practice topics from the same observed evidence before showing them the algorithm order. Evaluate required-job-gap-only and combined-history rankings on the same held-out learners.

The six ratings in `tests/fixtures/illustrative_ratings.csv` were invented to exercise tie handling. On that file alone the calculator produces MAE 3.500, Spearman 0.928 and mean absolute disagreement 3.333. These numbers demonstrate calculation only. Supply collected ratings with `--ratings` to obtain study results.

## Reproduce

```sh
.venv/bin/python scripts/evaluate_practice.py
.venv/bin/python scripts/evaluate_interviews.py
.venv/bin/python scripts/evaluate_academic.py --latency --repeats 30
.venv/bin/python scripts/evaluate_academic.py --ratings /private/path/independent_scores.csv
```

For an explicitly authorized provider experiment, first configure a compatible model, PostgreSQL and pgvector, index the question bank, then run `scripts/evaluate_interviews.py --live`. Semantic job evaluation requires `ENABLE_SEMANTIC_MATCH=true` and `scripts/evaluate_practice.py --semantic`. These options can incur charges. Record all versions and tuning choices, use a separate validation set for choosing thresholds and report test results only once. [Indexing setup](interview-engine.md)

## API latency experiment

On 5 December 2026 the local runner timed warm in-process ASGI GET requests, sequentially, against a fresh temporary SQLite database with one synthetic learner, one completed answer and the seeded bank. One warmup preceded 30 timed requests per endpoint. p50 is the median and p95 the nearest-rank 95th percentile. The request path includes routing, authentication where required, application database work and response serialization. It excludes network transit, TLS, browser rendering, PostgreSQL costs, concurrency and remote inference.

| Endpoint | p50 ms | p95 ms |
| --- | ---: | ---: |
| /api/v1/health | 1.48 | 1.92 |
| /api/v1/questions | 2.83 | 3.13 |
| /api/v1/dashboard | 2.23 | 2.53 |
| /api/v1/roadmap?days=7 | 2.83 | 3.42 |

For deployment measurement, record concurrent client count, hardware, dataset size, p50/p95/p99, error rate and separate provider timings. Vary cohort size and evidence history, then compare query plans and request traces before changing the schema.
