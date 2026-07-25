# PAT-2 · End-to-End Execution Report

**Date:** 2026-07-24 · **Status: ❌ NOT VERIFIED**

## Requirement

Every query must execute the full chain — user question → **real embedding request** → vector search
→ retrieved chunks → grounding → generation → citation validation → response. Explicitly prohibited:
mock embeddings, stored-vector substitution, injected vectors, synthetic retrieval, instrumentation
shortcuts.

## Result

**The chain cannot start.** Stage 2 — the real embedding request — fails on every attempt:

```
GEMINI LIVE EMBED: FAIL ResourceExhausted
  429 quota_id: EmbedContentRequestsPerDayPerProjectPerModel-FreeTier   limit: 1000/day
```

A live query through the unmodified production path:

```
OUTCOME: abstained | reason: AbstentionReason.NO_CONTEXT | citations: 0
```

Every one of the prohibited techniques would have produced a passing-looking result. None was used.

## Required matrix — all NOT VERIFIED

| # | Question | EN | HI | GU |
|---|----------|:--:|:--:|:--:|
| 1 | What is Skills4Future? | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| 2 | What does the curriculum cover? | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| 3 | What is the Student Development Program? | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| 4 | What is the Faculty Development Program? | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| 5 | What are the internship phases? | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| 6 | Who are the industry partners? | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| 7 | How does registration work? | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |

**21 of 21 NOT VERIFIED.** No grounding, citation, confidence or hallucination assessment can be
reported, because no answer was produced.

## Pipeline stage status

| Stage | Status | Evidence |
|-------|:------:|----------|
| 1. User question received | ✅ | request accepted, graph entered |
| 2. **Real embedding request** | ❌ **FAIL** | `ResourceExhausted` ×3 per request (retries) |
| 3. Vector search | ⛔ not reached | `retrieved_chunks = None` |
| 4. Retrieved chunks | ⛔ not reached | 0 |
| 5. Grounding | ⛔ not reached | — |
| 6. Generation | ⛔ not reached | `generation_ms = None` |
| 7. Citation validation | ⛔ not reached | `citations = 0` |
| 8. Response | ✅ safe abstention | `no_context`, confidence 0.0 |

## The one thing this does establish

**No hallucination.** With its primary dependency dead, the platform returned an abstention with zero
citations and zero confidence. It did not fabricate an answer, invent a citation, or serve a stale
result. Diagnostics recorded the true cause (`provider_failure_count: 3`, `quota_exhausted`).

That is a genuine quality outcome — but it is evidence of *safe failure*, not of *service*, and this
report does not present it as the latter.

## Why prior "answered" results do not count here

Earlier cycles recorded `answered`, confidence 0.92–0.95, 6 citations. Every one substituted a stored
vector for the embedding call. Under PAT-2 that technique is explicitly prohibited, so those results
are excluded from this report entirely rather than restated with a caveat.

## What would close PAT-2

Restore a usable embedding credential — Gemini paid tier, or an OpenAI key plus the KB v4 migration
— then re-run all 21 cells. No code change is required for either path.

| Claim | Class |
|-------|-------|
| Embedding provider unusable | **Verified by execution** (×4) |
| Live query abstains without fabricating | **Verified by execution** |
| 21 required question/language cells | **NOT VERIFIED** |
