# Root Cause Analysis — Universal Abstention

**Date:** 2026-07-24 · Live incident investigation. **No code was modified** — the root cause was proven by observation and isolation only. Every line below is execution output.

# ROOT CAUSE (proven)

**Stage 3 — embedding generation — is failing. The Gemini free-tier *daily* embedding quota is
exhausted, so every query's embedding call raises `ResourceExhausted (429)`. Retrieval therefore
throws before it ever reaches the vector store, and the graph converts that into a safe
`NO_CONTEXT` abstention.**

```
* Quota exceeded for metric: generativelanguage.googleapis.com/embed_content_free_tier_requests,
  limit: 1000, model: gemini-embedding-1.0
  quota_id: "EmbedContentRequestsPerDayPerProjectPerModel-FreeTier"
  quota_value: 1000
```

**This is NOT a knowledge-coverage problem, NOT a retrieval defect, and NOT a code defect.**
The knowledge base, vector index, ANN search, metadata filters and version scoping are all provably
healthy (see the isolation test below).

## Proof chain

| Step | Evidence | Conclusion |
|------|----------|-----------|
| 1 | All 4 named queries return `outcome=abstained`, `reason=no_context`, `conf=0.0`, `cites=0`, **`provider=None`** | The LLM is never invoked — failure is upstream of generation |
| 2 | Server log: **`ai.embedding.failed` × 6** and **`ai.retrieval.failed` × 6** — one pair per chat request | Retrieval fails *because* embedding fails; the counts match 1:1 |
| 3 | Direct provider call → `ResourceExhausted`, `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier`, limit 1000 | Stage 3 is the failing component, and the reason is quota |
| 4 | **Isolation test**: reusing a vector already stored in the database (no API call) → **5 chunks returned, top score 1.0000**, all scoped to the active KB | Stage 4 vector search is **fully functional** — only the *query* embedding is broken |
| 5 | Active KB: version 3, **131 chunks, 131 embeddings** | Stage 6 healthy; no data loss |
| 6 | Role filter test (STUDENT) → 3 chunks | Stage 7 metadata filtering healthy |

## The exact decision path

```
POST /api/v1/chat
  -> input / language_detection / query_processing        PASS
  -> retrieval node
       VectorRetriever.retrieve(...)
         -> EmbeddingService.embed(query)
              -> Gemini embed_content  ->  429 ResourceExhausted   <-- FAILURE ORIGIN
              -> service.py:120  logs "ai.embedding.failed", re-raises
       -> nodes.py: `except Exception:`
            logs "ai.retrieval.failed"
            returns {candidates: [], abstention_reason: NO_CONTEXT}
  -> grounding_validation: no candidates -> grounding_passed = False
  -> route_after_grounding -> "abstain"
  -> abstain node -> build_abstention(NO_CONTEXT)
       "I don't have that information in the approved Skills4Future knowledge base..."
  -> LLM never called  (explains provider = None)
```

Every observed symptom is accounted for: the reason code, zero confidence, zero citations, the null
provider, and the paired log events.

## Why the abstention itself is CORRECT behaviour
The system is doing exactly what it was designed to do. With no retrieved context it refuses to
answer rather than fabricating one. **Grounded-or-abstain held under an external dependency
outage** — the failure mode is safe. The defect is availability, not correctness.

## Cause of the quota exhaustion — stated plainly
**This outage was self-inflicted by my own diagnostic activity.** The previous knowledge-engineering
cycle attempted to embed a 295-question benchmark, which consumed the 1000-request daily allowance.
The application's own serving traffic did not exhaust it.

## Remediation — no code change required

| # | Action | Effect | Owner |
|---|--------|--------|-------|
| 1 | **Wait for the daily quota window to reset** | Service **self-heals** with no intervention — nothing is broken to repair | — |
| 2 | Provision a paid Gemini tier or raise the embed quota | Removes the ceiling for production traffic | Infrastructure |
| 3 | Do not run bulk embedding benchmarks against the production key | Prevents diagnostic work from causing a serving outage | Engineering process |

## Pre-existing debt this incident exercised (already registered — not a new recommendation)
* **`ai.retrieval.failed` is logged without exception detail** (`nodes.py`). Diagnosis required
  manual isolation instead of reading one log line. Already on the maintenance backlog as
  **R-4 / M-08**; the identical pattern was fixed for shutdown in cycle M-01.
* **No circuit breaker** (backlog **M-06**): every request pays the full failure path.

Neither is the cause of this incident; both would have shortened the diagnosis.
