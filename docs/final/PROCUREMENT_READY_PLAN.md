# Procurement-Ready Plan

**Date:** 2026-07-24 · Covers TASK 7 and TASK 8. **No provider activated.**

## The claim, and the proof

> When credentials arrive, adopting OpenAI requires **no application code change**.

Demonstrated by execution — configuration only, nothing recompiled:

```
$ S4F_AI_EMBEDDING_PROVIDER=openai S4F_AI_EMBEDDING_MODEL=text-embedding-3-small \
  S4F_AI_OPENAI_API_KEY=sk-test-placeholder  <run>

adapter built    : OpenAIEmbeddingAdapter dim 1536
runtime space    : openai:text-embedding-3-small@1536/cosine/l2#1 [3eb8dc66fbf404de]
embedding_provider_supported     pass  openai
embedding_credential_present     pass  present
embedding_space_compatible       fail  3eb8dc66fbf404de != e5f577f324510cd7
FATAL: embedding space mismatch ...
```

Two things happened, both intended:

1. **The adapter built and the provider was accepted** — procurement readiness is real.
2. **Startup refused**, because KB v4 does not exist yet. You cannot accidentally point production
   at a provider whose vectors are not in the database.

## What is already in place

| Prerequisite | Status |
|--------------|:------:|
| `OpenAIEmbeddingAdapter` (httpx, explicit `dimensions=1536`, width assertion) | ✅ implemented |
| `openai` in `SUPPORTED_EMBEDDING_PROVIDERS` | ✅ |
| `openai_api_key` / `openai_base_url` settings | ✅ |
| Quota-free OpenAI capability probe for readiness | ✅ |
| Embedding-space columns on `kb_versions` | ✅ migration applied |
| Startup + readiness + per-query space enforcement | ✅ |
| Bulk-workload credential enforcement | ✅ |
| Tests | ✅ 6 procurement + 23 space + 13 boot |

**Still required: two credentials.** Nothing else.

## Execution when credentials arrive

| # | Step | Code change? |
|---|------|:------------:|
| 1 | Set `S4F_AI_OPENAI_API_KEY` (production profile) | ❌ |
| 2 | Set `S4F_AI_BENCHMARK_OPENAI_API_KEY` — **separate provider project** | ❌ |
| 3 | Build KB v4 offline on the benchmark profile | ❌ |
| 4 | Validate v4 vs v3 (seven gates) | ❌ |
| 5 | Flip `S4F_AI_EMBEDDING_PROVIDER=openai` + `S4F_AI_EMBEDDING_MODEL=text-embedding-3-small` | ❌ |
| 6 | Activate v4 atomically, restart | ❌ |

The only caveat stated plainly: **the adapter has never made a live OpenAI call** — no credential
exists here. Its construction, dimension contract and failure classification are unit-tested; a live
call is Gate 0 of the migration.

## Procurement checklist

- [ ] OpenAI production key, billing enabled (no free-tier daily cliff)
- [ ] OpenAI benchmark key in a **different project** — same-project keys share the quota and defeat isolation
- [ ] `credential_fingerprint()` differs between the two
- [ ] Expected volume within the benchmark project's own limits
- [ ] Production readiness UP before starting

## TASK 8 — Bulk workloads can no longer spend the serving quota

### The incident this closes

A 295-question benchmark on serving credentials exhausted the daily embedding quota (1000 requests);
every user query abstained for the rest of the day. A second, independent exhaustion hit the
generation provider the same way. Neither was user traffic.

Quotas are metered per project/key, so **credential separation is the only control that works** —
scheduling and rate limiting share the same meter.

### Enforcement

`app/ai/embeddings/workload_governance.py`

| Workload | Blocked on `production` |
|----------|:-----------------------:|
| `BENCHMARK` | ✅ |
| `BULK_INGESTION` | ✅ |
| `MASS_EMBEDDING` | ✅ |
| `REGRESSION_EVALUATION` | ✅ |

Verified:

```
BLOCKED: REFUSING to run question-set benchmarking on the 'production' credential profile.
ALLOWED on benchmark profile
```

**Enforced where the embedder is constructed** (`ingestion/loader/orchestrator.py`), not only in
scripts — so any caller is covered, including future ones that never read this document. The
benchmark script now delegates to the same guard rather than carrying its own copy.

The error names the exact variables to set, because the failure it prevents costs a day of
availability and the remedy should not require reading source:

```
export S4F_AI_CREDENTIAL_PROFILE=benchmark
export S4F_AI_BENCHMARK_GEMINI_API_KEY=...   # a SEPARATE provider project
export S4F_AI_BENCHMARK_GROK_API_KEY=...
```

### Honest limitation

Profiles guarantee a job spends the credentials it was given. They **cannot** guarantee those
credentials belong to a different provider project — that is decided when the key is issued. A
benchmark key minted inside the production project shares the production quota and the isolation is
nominal. `credential_fingerprint()` detects reuse of the *same key*; it cannot detect two distinct
keys drawn from one project. That check belongs in procurement, which is why it is on the checklist
above.
