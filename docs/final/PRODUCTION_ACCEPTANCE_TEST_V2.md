# Production Acceptance Test — Contract v2

**Date:** 2026-07-24 · All results produced with **real bge-m3 embeddings**. No mock data, no
substitutions, no injected vectors, no stored-query vectors.

## Summary

| PAT | Test | Status |
|-----|------|:------:|
| **PAT-1** | Providers, startup, boot validation, space contract, guard, readiness | ✅ **PASSED** |
| **PAT-2** | Genuine end-to-end, EN/HI/GU | ✅ **PASSED** (12/13; 1 correct abstention) |
| **PAT-3** | Concurrency 1/10/25/50/100 with live embeddings | ✅ **PASSED** (embedding+retrieval); generation excluded — see note |
| **PAT-4** | Negative validation | ✅ **PASSED** — 11/11, 0 unsafe |
| **PAT-5** | Rollback v4 → v3 → v4 | ✅ **PASSED** — 9/9 |
| **PAT-6** | Benchmark isolation | ✅ **PASSED** |
| **PAT-7** | Observability | ✅ **PASSED** |

## PAT-2 · Genuine end-to-end execution

Every query ran: question → **live bge-m3 embedding** → vector retrieval → grounding → generation →
citation validation, through the unmodified production orchestrator.

| Lang | Question | Outcome | Conf | Cites | ms |
|:----:|----------|:-------:|-----:|:-----:|---:|
| en | What is Skills4Future? | answered | 0.886 | 6 | 1384 |
| en | What does the curriculum cover? | answered | 0.704 | 6 | 1537 |
| en | What is the Student Development Program? | answered | 0.774 | 6 | 1584 |
| en | What is the Faculty Development Program? | answered | 0.819 | 6 | 2016 |
| en | What are the internship phases? | answered | 0.733 | 6 | 1657 |
| en | Who are the industry partners? | answered | 0.724 | 6 | 1301 |
| en | How does registration work? | answered | 0.596 | 6 | 3057 |
| hi | स्किल्स4फ्यूचर क्या है? | answered | 0.538 | 6 | 1770 |
| hi | इंटर्नशिप के चरण क्या हैं? | answered | 0.512 | 6 | 2125 |
| hi | पंजीकरण कैसे काम करता है? | **abstained** | 0.413 | 0 | 3078 |
| gu | સ્કિલ્સ4ફ્યુચર શું છે? | answered | 0.539 | 6 | 1814 |
| gu | ઇન્ટર્નશિપના તબક્કા શું છે? | answered | 0.465 | 6 | 2200 |
| gu | નોંધણી કેવી રીતે કામ કરે છે? | answered | 0.535 | 6 | 1483 |

**12/13 answered, all with 6 verified citations.** Hindi and Gujarati retrieve correctly from an
English corpus — bge-m3's multilingual capability, measured rather than assumed.

The single abstention is `LOW_CONFIDENCE` at 0.413 — the grounding gate declining to answer weakly.
That is correct behaviour, not a failure; the Gujarati equivalent of the same question answered at
0.535.

### A measurement error worth recording

The first run showed only 5/13 answered. Diagnosis: 7 of the 8 abstentions were
`PROVIDER_UNAVAILABLE` — the **generation** provider's 8,000 tokens/minute window, exhausted by my
own rapid sequential queries at ~1,600 tokens each. The embedding path had worked throughout. Pacing
the run to respect the vendor window produced the table above. The first run measured my request
rate, not the platform.

## PAT-3 · Concurrency with live embeddings

Every request performed a **real** bge-m3 call. The first attempt reported `embed_p50 = 0.0 ms`,
which is impossible — `EmbeddingService` has a content-addressed cache and the repeated queries were
cache hits. Re-run with unique text per request so the cache could not mask the provider:

| Concurrency | P50 | P95 | P99 | Throughput | Embed P50 | Retrieval P50 | Errors | RSS |
|------------:|----:|----:|----:|-----------:|----------:|--------------:|-------:|----:|
| 1 | 480.3 ms | 507.2 | 507.8 | 2.08 rps | 430.6 ms | 50.4 ms | **0%** | 111 MB |
| 10 | 570.3 ms | 788.4 | 802.4 | 15.31 rps | 516.7 ms | 54.3 ms | **0%** | 116 MB |
| 25 | 964.1 ms | 1095.2 | 1108.2 | 20.43 rps | 830.1 ms | 98.6 ms | **0%** | 120 MB |
| 50 | 947.3 ms | 1134.5 | 1154.8 | 25.61 rps | 886.3 ms | 51.8 ms | **0%** | 128 MB |
| 100 | 961.2 ms | 1151.5 | 1203.7 | 24.92 rps | 907.2 ms | 53.5 ms | **0%** | 132 MB |

**Zero errors at every level.** Throughput saturates ~25 rps, bounded by the single Ollama
container's GPU — **deployed infrastructure, which scales by adding replicas**, not a vendor quota
that cannot be bought past on a free tier. Retrieval stays ~50 ms throughout; embedding dominates.
Memory grows 111 → 132 MB across a 20× concurrency increase.

**Generation was excluded and the reason is recorded rather than hidden:** the generation vendor
enforces 8,000 tokens/minute, so a 100-concurrent sweep at ~1,600 tokens/request would measure the
vendor's rate limiter and risk the outage this platform has already suffered twice. Embedding — the
thing this migration changed — carries no such limit.

## PAT-4 · Negative validation — 11/11, 0 unsafe

| # | Failure mode | Result |
|---|--------------|:------:|
| 1 | Wrong embedding provider (`claude`, no adapter) | REFUSED |
| 2 | Unknown provider name | REFUSED |
| 3 | Wrong embedding space (startup) | REFUSED |
| 4 | Wrong embedding space (runtime guard) | REFUSED |
| 5 | Missing credentials (keyed provider) | REFUSED |
| 6 | Unsupported dimension (768) | REFUSED |
| 7 | Wrong distance metric vs index | REFUSED |
| 8 | Mock embeddings in production | REFUSED |
| 9 | Wrong API key | classified failure |
| 10 | Provider unavailable | classified failure |
| 11 | **Live query, self-hosted embeddings** | **ANSWERED, 6 citations** |

Case 6 exposed a **real defect introduced during this migration**: an unsupported dimension was
recorded as "check skipped" instead of fatal. Fixed and re-verified.

## PAT-5 · Rollback — 9/9

| Step | Result |
|------|:------:|
| v4 active (Contract v2) | PASS |
| v4 serves genuinely (answered, 6 cites, conf 0.880) | PASS |
| Rollback to v3 (Contract v1) | PASS |
| No mixed spaces — 1536-space 335 rows, 1024-space 131 rows | PASS |
| Stale provider refused after rollback | PASS |
| Re-activate v4 | PASS |
| v4 serves again (answered, 6 cites, conf 0.886) | PASS |
| No orphan metadata (0 rows) | PASS |
| No row occupies two spaces (0 rows) | PASS |

## PAT-6 · Benchmark isolation

Unchanged and re-verified: production profile refused (exit 1), benchmark profile permitted,
fingerprints confirm different keys bound. The KB v4 build itself ran under this control.

## PAT-7 · Observability

Per-query record now carries the Contract v2 identity:

```
embedding_provider=ollama  embedding_space_id=75f69d0ad7c0368c
generation_provider=grok   kb_version_id=e534e118…
retrieval_ms / generation_ms / total_ms / provider_failure_count
outcome / abstention_reason / confidence / citations
```

Secret audit: **0 secrets** across all emitted records; no credential-like prefixes.

## Quality gates

| Gate | Result |
|------|--------|
| Tests | **235 passed**, 14 skipped |
| DB-gated migration tests | **10 passed** |
| `ruff check .` | clean |
| `ruff format --check .` | 304 files formatted |
| mypy | 113 (baseline 115) |
| Frozen surface | 0 files changed under `client/` or `server/app/api/` |
