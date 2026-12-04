# InterviewIQ project overview

**AI-Powered Interview Preparation and Placement Readiness Platform** is a B.Tech AIML major project for engineering students preparing for placements and internships. A student can trace a recommendation back to a job requirement, an assessed answer or a judged coding submission.

## Problem and objectives

A resume keyword list shows what a candidate mentions. An interview requires an explanation, evidence of individual contribution and reasoning about a trade-off. Students often practise on question lists disconnected from their projects and receive a single score without an actionable explanation. Faculty need a way to assign comparable exercises while respecting the boundary between assigned work and a student's private practice.

The project connects the evidence in a resume to target requirements, selects a question with an explicit reference rubric, identifies gaps in an answer and schedules targeted practice. The engineering objectives include reproducible scoring, resumable interviews, authorized cohort summaries, inspectable evidence and useful behavior when external services are unavailable.

## User journeys

| Participant | Starting point | Completed work |
| --- | --- | --- |
| Student | Register and select a target role | Upload a versioned resume, inspect extracted evidence, match a job, take a text or voice interview, download results and follow a 7- or 30-day plan |
| Faculty or placement officer | Sign in to an assigned cohort | Select a category, difficulty, questions and deadline, assign practice, read authorized completion and score summaries, export CSV |
| Administrator | Bootstrap an operator account | Set roles, maintain cohort membership, edit the question bank, manage registration and inspect system/provider status |
| Researcher | Use synthetic fixtures | Reproduce baseline extraction, matching, retrieval, ranking, scoring checks and local API latency. Supply independent rater scores for a separate study |

## Scope and interpretation

The skill taxonomy normalizes names, related tools provide partial evidence and optional embeddings add semantic matches. An original question bank spans technical foundations, HR and behavioral practice. Rubric dimensions and weights produce a reproducible total from validated inputs. Students can inspect strengths, missed concepts, cited text and a reference explanation. A dedicated external runner supplies coding verdicts when configured. The local interface distinguishes unavailable integrations and unassessed work from observed scores.

The readiness indicator averages available practice signals. A student's score can change when the mix of available evidence changes. A transcript omits aspects of spoken delivery, and a resume can omit skills the student possesses. The project measures practice and document coverage. Hiring predictions, facial inference and personality or demographic assessment are outside its scope.

The [architecture](SYSTEM_ARCHITECTURE.md), [methodology](AIML_METHODOLOGY.md) and [evaluation record](AI_EVALUATION.md) describe execution, formulas and evidence. The [rebuild guide](LEARN_TO_REBUILD.md) provides an independent implementation sequence.
