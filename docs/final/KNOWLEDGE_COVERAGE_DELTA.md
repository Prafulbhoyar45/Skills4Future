# Knowledge Coverage Delta — Before vs After

**Date:** 2026-07-24 · Priority-1 knowledge execution. **No** architecture, retrieval, embedding, LangGraph, prompt, API, frontend, backend or chunking change was made. Every figure is execution output.

> ### Publication status — staged, not yet live (stated plainly)
> The four documents are **built, validated and staged**; the KB version has **not** been published.
> Publishing requires embedding the new chunks, and the Gemini free tier is at its **daily** cap:
> `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier, limit: 1000` (verified twice this cycle).
>
> This is an **infrastructure quota limit, not a knowledge defect**. Everything else — content
> recovery, ingestion, authoring, validation, and the full before/after measurement — is complete,
> because the coverage analyser is corpus-based and needs no embeddings.

## Headline

| | Baseline (KB v3) | **Proposed (v3 + P1)** | Δ |
|--|:---------------:|:----------------------:|:--:|
| Documents | 27 | **31** | +4 |
| Chunks | 131 | **154** | +23 |
| **Covered** | 192 (66.0%) | **205 (70.4%)** | **+13 (+4.4 pts)** |
| Partial | 71 (24.4%) | 63 (21.6%) | −8 |
| **Missing** | 28 (9.6%) | **23 (7.9%)** | **−5** |

## Incremental contribution (each action applied to the baseline alone)

| Corpus | Covered | Partial | Missing | Δ covered |
|--------|:------:|:-------:|:-------:|:---------:|
| baseline | 192 (66.0%) | 71 | 28 | — |
| baseline + A1 | 192 (66.0%) | 71 | 28 | **+0** |
| baseline + A2 | 193 (66.3%) | 72 | 26 | +1 |
| baseline + A3 | 203 (69.8%) | 63 | 25 | **+11** |
| baseline + A4 | 193 (66.3%) | 70 | 28 | +1 |
| **baseline + ALL** | **205 (70.4%)** | 63 | 23 | **+13** |

The combined gain (+13) exceeds the sum of isolated COVERED gains (+13 vs 11+1+1) because some
questions need facts from more than one new document — e.g. eligibility phrasing plus registration
detail.

## Topic-level delta (only topics that moved)

| Topic | Before | After | Δ | Driver |
|-------|:------:|:-----:|:--:|--------|
| eligibility | 60% | **80%** | +20 | A3 |
| sdp | 33% | **50%** | +17 | A4 |
| internship_1 | 88% | **100%** | +12 | A3 (cycle dates) |
| internship_2 | 88% | **100%** | +12 | A3 |
| internship_3 | 88% | **100%** | +12 | A3 |
| internship_4 | 88% | **100%** | +12 | A3 |
| internship_5 | 88% | **100%** | +12 | A3 |
| internship_6 | 88% | **100%** | +12 | A3 |
| projects | 90% | **100%** | +10 | A3 |
| certification | 56% | 62% | +6 | A2 |

**Unchanged (as predicted):** policies 17% · events 25% · resources 33% · placement 50% ·
mentors 60% · contact 33%. These depend on pages the official site **does not publish** (all 404).
No knowledge action can move them; they require the programme owner to publish content.

## Honest ceiling
Coverage moved 66.0% → 70.4%. It did **not** reach the ~78% projected in the roadmap. The projection
assumed A1 would contribute; measured under a term-presence metric it contributed **0** (see the
execution report for why this is a metric blind spot, not a failed action). The remaining gap to
"Excellent" is dominated by **unpublished source material**, not by work still available to us.
