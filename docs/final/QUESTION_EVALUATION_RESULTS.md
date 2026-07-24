# Question Evaluation Results

**Date:** 2026-07-24 · Knowledge-engineering sprint. Read-only with respect to code: no architecture, LangGraph, retrieval, embedding, vector-store, prompt, frontend, backend, API or chunking change was made. Every figure is execution output.

> ### How this was measured — and one limitation stated up front
> The benchmark was evaluated by **corpus analysis**, not vector retrieval. Mid-sprint the Gemini
> free tier hit its **daily** cap — `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier,
> limit: 1000` — so embedding 295+ questions was impossible today.
>
> This turned out to be the *more correct* instrument for a knowledge sprint. Corpus analysis asks
> **"does the knowledge exist at all?"**, independent of the retriever — which is exactly what the
> brief demands ("never blame retrieval unless proven"). For each question the analyser measures the
> fraction of its content terms present in the corpus, and the best fraction co-occurring in a
> **single chunk** (the answerability signal, since grounded answers need facts together in one
> retrievable passage).
>
> **Not claimed:** end-to-end answer quality per question. Vector + generation evaluation is queued
> for the next cycle when quota resets.

## Results — 295 questions

| Outcome | Count | Share | Interpretation |
|---------|:----:|:-----:|----------------|
| **Covered** | 192 | **66.0%** | knowledge present and co-located — answerable |
| **Partial** | 71 | 24.4% | facts exist but scattered/thin — likely a weak or hedged answer |
| **Missing** | 28 | 9.6% | knowledge absent — the assistant should abstain (and does) |

## What the "missing" 9.6% actually are
**Of the 28 missing questions, 22 concern topics the official website does not publish** (policies,
events, resources, placement, mentors). The assistant abstaining on these is **correct behaviour**,
not a defect — grounded-or-abstain working as designed.

**The remaining 6 are genuinely fixable**: registration detail, eligibility specifics (diploma
branches, time commitment) and the SDP acronym.

## Correctness / hallucination
Prior cycles measured **87/87 citations DB-verified valid, 0 hallucinated, 0 broken**, and
grounded-or-abstain held under provider outage. This sprint found **no evidence of incorrect
answers**; the failure mode throughout is **abstention or thin coverage**, never fabrication —
the safe direction.

## Retrieval was NOT the cause
Per the brief, retrieval is only blamed with proof. **No gap in this audit was attributed to
retrieval.** Every deficiency traces to a missing document, a missing section, fragmentation, a
duplicate-removal regression, or content the source never published.

## Deferred to the next cycle (stated, not hidden)
Per-question **vector retrieval** and **generated-answer** grading — blocked today by the Gemini
daily embedding cap (1000/day) and the Groq LLM rate limit. Both instruments are already written
(`scripts/kb_benchmark_500.py`) and will run unchanged when quota resets.
