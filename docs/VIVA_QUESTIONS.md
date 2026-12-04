# Viva questions and answers

1. **What problem does InterviewIQ solve?** It connects a student's document evidence, a target role, interview answers and coding results to an actionable practice plan. Show one missing required skill and the roadmap entry it generates.

2. **Where is the AIML contribution?** Learned embeddings represent semantic context, optional language-model inference produces grounded questions and dimension judgments, and statistical retrieval ranks candidate questions. The software combines those outputs with deterministic scoring, state transitions and personalization. No model is trained from scratch.

3. **Can the project run without a model key?** Yes. Document parsing, dictionary matching, TF-IDF retrieval, labeled low-confidence practice feedback, reporting and roadmap logic run locally. Transcription requires the provider and coding execution requires a real external runner.

4. **How does canonicalization change a skill match?** Token-aware aliases map variant spellings to the same taxonomy entry while retaining the original sentence. This improves recall. Overly permissive aliases can cause false positives, so fixtures should include ambiguous words and punctuation-heavy skills.

5. **What happens with a scanned PDF?** Without extractable text, normal PDF decoding cannot supply evidence. The API reports the limitation. An OCR addition would need page-level provenance and recognition confidence.

6. **How is a job compatibility score computed?** Sum requirement weights times credit and divide by total requirement weight. Required is 2 and preferred is 1. Exact receives 1, partial 0.5, missing 0. Multiplying by 100 gives a document coverage percentage. No recognized requirements yields no score.

7. **Why can embeddings help and also mislead?** Similar vectors may connect paraphrases with little lexical overlap. Similarity may express association instead of direct skill evidence. A semantic hit earns partial credit and includes the source excerpt and threshold.

8. **What is the difference between cosine similarity and distance?** Cosine similarity is the normalized dot product. Higher cosine indicates a closer direction. Cosine distance commonly equals one minus similarity, so an ascending distance sort returns nearest vectors first.

9. **What is the RAG unit?** One curated question, category, concepts and reference form a retrievable chunk. The selected source ID accompanies the turn. The model receives that reference and question, and the backend validates generation against the source.

10. **Why fuse ranks instead of adding raw lexical and cosine scores?** The scales differ. Each rank contributes 1/(60 + rank), which gives multiple retrieval methods a common basis. A relevant vector result can still be missed if earlier metadata filtering excluded the item.

11. **What makes the interview adaptive?** The previous measured score changes the target difficulty. Missing concepts can trigger a single clarification that quotes the response. The selector excludes already asked questions and sometimes explores another topic. Assigned assessments preserve their fixed question set.

12. **Who calculates the final score?** The application calculates the weighted sum after validating dimension names, counts, ranges and evidence. The model can propose individual judgments. The result stores the model, evaluation timestamp, rubric and prompt version.

13. **What if the model emits a plausible quote that the student never said?** Exact substring validation rejects it, and local DEMO assessment is recorded with its uncertainty and provider label. An exact quote can still be interpreted incorrectly, which is why human-rater evaluation matters.

14. **Why use different rubrics?** Technical questions emphasize correctness and concepts. Behavioral questions look for situation, task, action and result, while HR questions include specificity and self-awareness. Scoring all three by technical terminology would systematically disadvantage other response types.

15. **How is speech speed calculated?** Divide the transcript word count by actual recording minutes. A 45-second, 90-word answer gives approximately 120 WPM. Transcription and timing errors affect the estimate. No conclusions about honesty, intelligence or accent follow from speed.

16. **How is student code isolated?** FastAPI sends code and fixed test inputs to an independently administered sandbox under explicit limits. The service returns verdicts and available metrics. With no sandbox endpoint, execution stays unavailable. Isolation properties must be verified in the runner deployment.

17. **What makes a recommendation personal?** The ranking uses the latest job's missing requirements, recent rubric history, difficulty trend and judged failures for that student. Two students selecting the same role can receive different plans. Completion belongs to a stable per-user activity key.

18. **What does a null readiness score mean?** There is no available component evidence. Scoring an empty learner as zero would conflate absence of assessment with a poor result. A later component can change the mean even if previous scores stay the same.

19. **Why keep interview history in JSON?** One bounded history can preserve prompt, rubric and evidence snapshots and commit them together with the new active question. Large cohorts and long histories would benefit from normalized turn/score tables for analytics. The ERD documents this trade-off.

20. **What prevents a student from viewing another student's resume?** Every private operation must filter by the signed-in user and the requested record. A cookie only establishes identity. Faculty access uses the cohort-assignment relationship and does not inherit raw student documents or recordings.

21. **What if two tabs submit the same answer?** The server checks the active question and version. A stale submission gets a conflict and can reload. This preserves recorded progress. Exact-once external inference cost needs a separate request-reservation or idempotency scheme.

22. **How would you validate answer scoring scientifically?** Obtain independent human dimension scores on de-identified held-out answers. Freeze the rubric, measure disagreement and compare model totals to mean human ratings with MAE and Spearman. Separate local fallbacks. Report uncertainty and per-rubric error.

23. **Why do recall@5 and precision@5 differ so much here?** A query with one known relevant result can have full recall when that item appears anywhere in the top five and precision of only 0.2. Sparse relevance judgments also count unjudged items as irrelevant in this fixture.

24. **What does the latency benchmark prove?** It measures warm in-process ASGI round trips on a temporary SQLite database. It does not measure network delay, cloud PostgreSQL, concurrent load, external API time or browser rendering. Reproduce the published method before comparing numbers.

25. **Can these scores predict hiring?** The evidence supports practice feedback and document coverage. The platform has no labeled hiring-outcome dataset or validated predictive model for employment. A defensible claim needs a matching outcome measure and representative evaluation.

26. **Which single improvement would you prioritize?** Collect an independently annotated pilot set containing alternative correct answers and confidently wrong ones. Compare local, live and human judgments and inspect where feedback changes. This tests whether a technically functioning pipeline measures what learners and instructors value.
