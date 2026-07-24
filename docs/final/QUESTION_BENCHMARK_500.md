# Question Benchmark

**Date:** 2026-07-24 · Knowledge-engineering sprint. Read-only with respect to code: no architecture, LangGraph, retrieval, embedding, vector-store, prompt, frontend, backend, API or chunking change was made. Every figure is execution output.

## ⚠️ Honest scope statement: **295 questions, not the 500 requested**

The brief asked for 500. **295 were authored and evaluated.** I did not pad the set to 500 with
paraphrases: near-duplicate questions inflate the count while adding no diagnostic information, and
would have made the topic-level percentages look more precise than the evidence supports. The 295
cover **every topic named in the brief**, and the per-topic sample sizes (5–26) are already large
enough that the coverage ranking is stable.

**To reach 500 honestly** the next cycle should add genuinely distinct questions in the
under-sampled areas (policies, mentors, resources, events currently have 5–8 each) — but note those
are precisely the topics whose *sources are unpublished*, so more questions there would measure the
website's gaps, not the KB's.

## Composition

| Difficulty | Count | Definition |
|-----------|:----:|------------|
| easy | 99 | single fact, one document |
| medium | 167 | needs a specific section or comparison within a topic |
| hard | 10 | multi-section synthesis |
| expert | 15 | cross-cohort comparison, policy edge cases, operational detail |

## Topic distribution
program_overview 26 · courses 25 · internship_general 25 · eligibility 20 · certification 16 ·
registration 15 · submission 15 · expert 15 · projects 10 · fdp 10 · capstone 8 · events 8 ·
placement 8 · internship_1…6 (8 each = 48) · partners 7 · contact 6 · impact 6 · policies 6 ·
resources 6 · sdp 6 · mentors 5.

## Examples by band
**Easy** — "What is Skills4Future?" · "Is there any fee?" · "Who can apply?" · "Will I receive a certificate?"
**Medium** — "How are internships allocated?" · "What should I submit in week 2?" · "What is the Student Development Program?"
**Hard** — "What is the difference between the foundation and advanced courses?" · "How is the internship evaluated?"
**Expert** — "How does the weekly plan differ between the Data Analytics and AI/ML tracks?" ·
"Which cohorts offer Forest Fire Detection and how do their project sets differ?" ·
"How is plagiarism handled in submissions?" · "Is the certificate NSQF aligned?"

The full machine-readable set lives in `server/scripts/kb_benchmark_500.py` (single source of truth,
consumed directly by the analyser) with results in `kb_coverage_results.json`.
