# Knowledge Coverage Audit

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

## Corpus under audit
**Active KB: 27 documents · 131 chunks · 114,684 characters.**

## Headline result

| Verdict | Count | Share |
|---------|:----:|:-----:|
| **Covered** (facts co-located in one chunk) | **192** | **66.0%** |
| **Partial** (facts scattered / thin) | 71 | 24.4% |
| **Missing** (knowledge absent) | 28 | 9.6% |

## By difficulty

| Difficulty | n | Covered | Missing |
|-----------|:-:|:-------:|:-------:|
| easy | 99 | 63.6% | 8 |
| medium | 167 | 68.9% | 15 |
| hard | 10 | 70.0% | 0 |
| **expert** | 15 | **46.7%** | **5** |

Expert coverage is the weakest band — expected, and the clearest target for Priority 2 work.

## Coverage matrix (worst first)

| Topic | n | Covered | Partial | Missing | Coverage | Confidence | Priority |
|-------|:-:|:-------:|:-------:|:-------:|:--------:|:----------:|:--------:|
| policies | 6 | 1 | 2 | 3 | **17%** | high | P3 — source absent |
| events | 8 | 2 | 3 | 3 | **25%** | high | P3 — source absent |
| sdp | 6 | 2 | 4 | 0 | **33%** | medium | P2 |
| contact | 6 | 2 | 3 | 1 | **33%** | high | P2 |
| resources | 6 | 2 | 3 | 1 | **33%** | high | P3 — source absent |
| registration | 15 | 6 | 9 | 0 | **40%** | high | **P1 — fixable now** |
| expert | 15 | 7 | 3 | 5 | 47% | medium | P2 |
| capstone | 8 | 4 | 3 | 1 | 50% | medium | P2 |
| placement | 8 | 4 | 4 | 0 | 50% | high | P3 — source absent |
| impact | 6 | 3 | 3 | 0 | 50% | medium | P2 |
| certification | 16 | 9 | 4 | 3 | 56% | medium | P2 |
| eligibility | 20 | 12 | 3 | 5 | 60% | medium | P1 |
| mentors | 5 | 3 | 2 | 0 | 60% | low | P3 — source absent |
| program_overview | 26 | 18 | 6 | 2 | 69% | high | P2 |
| internship_general | 25 | 19 | 6 | 0 | 76% | high | P2 |
| courses | 25 | 20 | 2 | 3 | 80% | high | P2 |
| submission | 15 | 12 | 2 | 1 | 80% | high | — |
| partners | 7 | 6 | 1 | 0 | 86% | high | — |
| internship_1 … internship_6 | 8 each | 7 | 1 | 0 | **88%** | high | — |
| projects | 10 | 9 | 1 | 0 | 90% | high | — |
| fdp | 10 | 9 | 1 | 0 | 90% | high | — |

**The internship and project knowledge — the core of the offering — is the strongest area (88–90%).**
The weakness is concentrated in *administrative* knowledge: policies, events, registration,
placement, resources.
