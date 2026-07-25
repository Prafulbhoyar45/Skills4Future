# Production Acceptance Test Report

**Date:** 2026-07-24 · **Board:** Enterprise Production Acceptance Board · **Method:** execution
evidence only. No substitutions were used in any test whose specification prohibited them.

## Summary

| PAT | Test | Status |
|-----|------|:------:|
| **PAT-1** | Production credentials + startup/boot/space/guard/readiness | ⚠️ **PARTIAL** |
| **PAT-2** | Genuine end-to-end execution (7 questions × EN/HI/GU) | ❌ **NOT VERIFIED** |
| **PAT-3** | Provider-backed concurrency 1/10/25/50/100 | ❌ **NOT VERIFIED** |
| **PAT-4** | Negative validation (8 failure modes) | ✅ **PASSED** — 11/11 cases, 0 unsafe |
| **PAT-5** | Rollback (KB v4 → v3) | ⚠️ **PARTIAL** — mechanism verified, v4 scenario not |
| **PAT-6** | Benchmark isolation | ✅ **PASSED** |
| **PAT-7** | Observability | ✅ **PASSED** (one gap noted) |

**3 passed · 2 partial · 2 not verified.**

Every failure traces to one external cause: **no usable embedding credential.** Gemini is
quota-exhausted (probed four times, hours apart); no OpenAI key exists.

## PAT-4 · Negative validation — PASSED

**11 cases, 0 unsafe.** Each executed in a clean subprocess so settings and boot validation were
genuinely re-evaluated.

| # | Failure mode | Expected | Result |
|---|--------------|----------|:------:|
| 1 | Wrong embedding provider (no adapter) | refuse startup | REFUSED |
| 2 | Unknown provider name | refuse startup | REFUSED |
| 3 | Wrong embedding **space** (openai vs gemini KB) | refuse startup | REFUSED |
| 4 | Wrong embedding space at **runtime** | refuse query | REFUSED |
| 5 | Missing credentials | refuse startup | REFUSED |
| 6 | Wrong dimension vs `vector(1536)` | refuse startup | REFUSED |
| 7 | Wrong metric vs `vector_cosine_ops` | refuse startup | REFUSED |
| 8 | Mock embeddings in production | refuse startup | REFUSED |
| 9 | Wrong API key | classified failure | REFUSED |
| 10 | Provider unavailable | classified failure | REFUSED |
| 11 | **Quota exhaustion (live)** | abstain, 0 citations | ABSTAINED |
| — | Multiple active KB | DB rejects | `IntegrityError` (PAT-5) |

Sample evidence:
```
[4] REFUSED: Embedding space mismatch — refusing to serve.
    runtime=openai:text-embedding-3-small@1536/cosine/l2#1 [3eb8dc66fbf404de]
[11] OUTCOME: abstained | reason: no_context | citations: 0
```

**Every failure mode failed safely, deterministically, without fabricating an answer, and without
violating the Embedding Space Contract.**

### Two defects found in PAT-4

Neither is unsafe — all cases still refused correctly — but both degrade runbook accuracy and are
recorded rather than waived:

| Defect | Evidence | Impact |
|--------|----------|--------|
| **Wrong API key misclassified** as `not_configured` instead of `unauthorized` | `[9] REFUSED: InvalidArgument -> not_configured` | An operator is told to *set* a variable that is already set |
| **Provider-unavailable misclassified** as `other` instead of `unavailable` | `[10] REFUSED: RuntimeError -> other` | Loses the signal that distinguishes a transient outage from an unknown fault |

Severity: LOW. Confidence: HIGH. Class: verified by execution. Implementation is closed, so these
are reported to the owning team, not fixed here.

## PAT-7 · Observability — PASSED

Captured from one real request:

| Requirement | Result |
|-------------|--------|
| Provider metrics | `ai_provider_calls_total{outcome=failure,provider=gemini,role=embedding} = 3` |
| Quota metrics | `ai_provider_quota_exhausted_total{provider=gemini,role=embedding} = 3` |
| Logs | `ai.provider.failed` ×3 → `ai.provider.down` → `ai.embedding.failed` → `ai.retrieval.failed` → `ai.query.completed` |
| **Space IDs** | `embedding_space_id = e5f577f324510cd7` |
| KB version | `kb_version_id = None` — see gap below |
| Correlation IDs | context vars set and readable |
| **No secrets logged** | **0 secrets found**, no `gsk_`/`AIza`/`sk-` prefixes across 2,394 chars / 8 records |

Per-query diagnostic record:
```
query_id=9200ce63…  embedding_space_id=e5f577f324510cd7  embedding_provider=gemini
generation_provider=grok  retrieval_ms=3253.1  provider_failure_count=3
outcome=abstained  abstention_reason=no_context  confidence=0.0  citations=0
```

**Gaps:**
* `kb_version_id` is null when retrieval fails upstream — expected (nothing resolved it), but it means
  KB version is not observable on failed requests.
* **Tracing NOT VERIFIED**: correlation/trace context variables are set and readable, but their
  propagation *into emitted log records* was not confirmed in this capture.

## Cross-cutting evidence

| Item | Value | Class |
|------|-------|-------|
| Test suite | 237 passed, 14 skipped | Automated test |
| Lint | `ruff check .` clean at CI scope | Execution |
| Types | mypy 113 (below the 115 baseline) | Execution |
| Active KB versions | exactly 1 (v3), DB-enforced | Execution |
| Embeddings | 335, unchanged | Execution |
| Frozen surface | **0 files** changed under `client/` or `server/app/api/` | Execution |
| Generation provider | live, 7924/8000 tokens remaining | Execution |
| Embedding provider | quota-exhausted ×4 | Execution |

## Blocking chain

```
No embedding credential
  ├─ PAT-1 cannot complete (no live embedding call)
  ├─ PAT-2 blocked  (21/21 cells NOT VERIFIED)
  ├─ PAT-3 blocked  (provider-backed concurrency impossible)
  └─ PAT-5 blocked  (KB v4 cannot be built)
```

PAT-4, PAT-6 and PAT-7 are independent of that chain and all passed.
