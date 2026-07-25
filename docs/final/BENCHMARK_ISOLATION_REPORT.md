# PAT-6 · Benchmark Isolation Report

**Date:** 2026-07-24 · **Status: ✅ PASSED** · Verified by execution.

## Requirement

Attempt `kb_benchmark_500.py` with production credentials → execution must be **refused**. Run again
with benchmark credentials → execution must be **allowed**.

## PAT-6a — production credentials: REFUSED

```
$ S4F_AI_CREDENTIAL_PROFILE=production python -m scripts.kb_benchmark_500

REFUSING to run question-set benchmarking on the 'production' credential profile.
  export S4F_AI_CREDENTIAL_PROFILE=benchmark
  export S4F_AI_BENCHMARK_GEMINI_API_KEY=...   # a SEPARATE provider project
  export S4F_AI_BENCHMARK_GROK_API_KEY=...

exit = 1
```

Refused **before the first provider call**, with a non-zero exit and an actionable message.

## PAT-6b — benchmark credentials: ALLOWED

```
$ S4F_AI_CREDENTIAL_PROFILE=benchmark \
  S4F_AI_BENCHMARK_GEMINI_API_KEY=... S4F_AI_BENCHMARK_GROK_API_KEY=... python -c ...

GUARD PASSED - benchmark permitted on isolated credentials
```

## PAT-6c — the isolation is real, not nominal

The critical question is not whether the guard *permits* the run, but whether the benchmark actually
spends **different** credentials. Verified by non-reversible fingerprint:

```
profile            : benchmark
gemini fingerprint : b0962662e937
== production fp   : 4d3e66cdac1f
keys differ        : True
```

The production key is **not** bound when the benchmark profile is active. Omission does not fall
back — a benchmark profile with no scoped keys raises at settings construction rather than
inheriting production credentials.

## Why this is the control that matters

The platform suffered **two** provider outages on 2026-07-24, both caused by evaluation work
draining the serving quota — a 295-question benchmark exhausted the daily embedding budget, and
diagnostic generation exhausted the per-model token budget. Neither was user traffic.

Provider quotas are metered per key, so credential separation is the only mechanism that can prevent
this. Scheduling and rate limiting share the same meter.

Enforcement is at the point the embedder is **constructed** (`ingestion/loader/orchestrator.py`), not
only inside scripts, so any caller is covered — including future ones that never read the runbook.

## Coverage

| Workload | Blocked on production profile | Class |
|----------|:-----------------------------:|-------|
| `BENCHMARK` | ✅ | Verified by execution + automated test |
| `BULK_INGESTION` | ✅ | Verified by automated test |
| `MASS_EMBEDDING` | ✅ | Verified by automated test |
| `REGRESSION_EVALUATION` | ✅ | Verified by automated test |

## Limitation, stated plainly

The benchmark credentials used in PAT-6b were **placeholder values**, not real keys from a separate
provider project. What is proven is the **mechanism**: the guard refuses on production, permits on
benchmark, and binds different credentials. What is **NOT VERIFIED** is that a real benchmark key
exists in a genuinely separate provider project — profiles cannot enforce that, because it is decided
when the key is issued. Two distinct keys minted inside one project would share a quota and the
isolation would be nominal.

That check belongs to procurement and is on the checklist in `CREDENTIAL_ISOLATION_GUIDE.md`.

| Claim | Class |
|-------|-------|
| Production credentials refused, exit 1 | **Verified by execution** |
| Benchmark credentials permitted | **Verified by execution** |
| Different keys actually bound | **Verified by execution** (fingerprints) |
| No fallback to production keys on omission | **Verified by automated test** |
| Benchmark key belongs to a separate provider project | **NOT VERIFIED** — procurement-controlled |
