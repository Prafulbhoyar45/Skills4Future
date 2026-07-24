# Reliability Review

**Date:** 2026-07-24 · Independent post-production engineering audit. Read-only: no code, schema, prompt, embedding, retrieval or frontend behaviour was modified. Every figure is execution output.

## Overall: **6.0 / 10**

## What works (verified)

| Capability | Evidence |
|------------|----------|
| Graceful degradation | under **30 × HTTP 429** from the LLM provider the system **abstained rather than fabricated** — the correct failure mode, verified live |
| Retries with backoff | provider adapter retries on 429/5xx (`max_retries`), non-retryable errors surface structured |
| Timeouts | `httpx.AsyncClient(timeout=ai.request_timeout_seconds)` on provider calls; DB `statement_timeout` 30 s |
| Provider fallback chain | `ProviderRouter` iterates primary → fallbacks; terminal failure raises `ProviderUnavailableError` → abstention |
| Rollback | immutable KB versions; v1 verified intact (204 chunks) while v2 serves; one-statement rollback |
| Connection resilience | pool 10 + overflow 20, `pool_timeout` 30 s, `pool_recycle` 1800 s, `pool_pre_ping` |
| Concurrency | 20 parallel requests served in **458 ms**, all HTTP 200 |

## Gaps

### R-1 (High) — Circuit breaker documented but absent
The `ProviderRouter` docstring claims *"fallback chain + circuit-breaking (LLD §11)"*. Source
inspection finds **no breaker**: no state machine, no failure threshold, no half-open probe.
**Impact:** during the observed 429 storm every request paid the full retry+timeout traversal —
abstentions took **~4.4 s** each versus ~1.0–2.6 s normally. Under a sustained outage this converts
a provider incident into a latency incident for all users.
**Recommendation:** implement the documented breaker. **Effort:** 2–3 days. **Priority:** P1.

### R-2 (Medium) — No disaster-recovery plan or rehearsal
No backup/restore procedure, RTO/RPO, or restore drill exists among 211 documents. Immutable KB
versioning provides *logical* rollback but not *physical* recovery. **Effort:** 1 week. **Priority:** P2.

### R-3 (Medium) — Shallow health checks
`/health` reports only `configuration` and `database`. Provider and vector-store health are not
surfaced, so an LLM or pgvector outage leaves the service reporting healthy. **Effort:** hours. **Priority:** P2.

### R-4 (Medium) — Silent failure path
`nodes.py:97` catches all retrieval exceptions and logs `ai.retrieval.failed` **without exception
detail**. During this programme that turned a simple misconfiguration into a multi-step
investigation. **Recommendation:** log `exc_info` at ERROR. **Effort:** hours. **Priority:** P2.

### R-5 (Low) — Config drift
`pool_pre_ping` defaults to `True` in code but is disabled in the operational environment
(a platform workaround), so the deployed configuration differs from the reviewed default.
