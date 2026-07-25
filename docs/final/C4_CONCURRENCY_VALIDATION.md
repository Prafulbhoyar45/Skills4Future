# C-4 · Concurrency Validation

**Date:** 2026-07-24 · **Status: ⚠️ PARTIALLY VERIFIED** — infrastructure tier measured;
end-to-end concurrency NOT VERIFIED.

## Scope, stated before the numbers

| Tier | Status | Why |
|------|:------:|-----|
| Space guard + active-version resolution + pgvector ANN + SQLAlchemy pool | **MEASURED** | No provider dependency |
| Query embedding under concurrency | **NOT VERIFIED** | Provider quota exhausted (C-3) |
| Generation under concurrency | **NOT RUN — deliberately** | See below |

**On deliberately not load-testing generation.** Groq enforces a per-model daily token budget; a
100-concurrent generation sweep would consume it and reproduce the exact outage this platform
suffered twice. An auditor must not create the incident being audited. This is a judgement, and it is
recorded as one rather than presented as a measurement.

The query vector is **pre-computed from storage** because the embedder is down. The measurement is
therefore of the request path *up to* the provider calls — real code, real pool, real ANN search,
real guard — and is not offered as end-to-end evidence.

## Configuration under test

```
pool_size=10  max_overflow=20  => 30 max connections
retrieval_top_k=20   ·   131 active chunks / 335 total vectors
200 requests per concurrency level
```

## Results — executed

| Concurrency | P50 (ms) | P95 (ms) | P99 (ms) | Max (ms) | Throughput (req/s) | Error rate |
|------------:|---------:|---------:|---------:|---------:|-------------------:|-----------:|
| 1 | 48.02 | 50.64 | 52.12 | 68.79 | 20.7 | **0.00%** |
| 5 | 50.03 | 57.60 | 68.85 | 79.24 | 97.0 | **0.00%** |
| 10 | 50.53 | 77.16 | 84.33 | 84.58 | 181.8 | **0.00%** |
| 25 | 73.37 | 256.18 | 266.78 | 279.06 | 243.4 | **0.00%** |
| 50 | 165.10 | 361.18 | 424.98 | 440.40 | 240.5 | **0.00%** |
| 100 | 317.14 | 586.39 | 760.84 | 763.11 | 238.5 | **0.00%** |

**Zero errors at every level.** No pool-exhaustion failures, no timeouts, no dropped requests.

## Interpretation

**Throughput saturates at ~240 req/s around concurrency 25** — consistent with the 30-connection
pool ceiling. Beyond that, latency grows roughly linearly (P50 73 → 165 → 317 ms) while throughput
holds flat. That is textbook queueing behaviour and the *healthy* shape: the system degrades in
latency rather than shedding requests or erroring.

At 100 concurrent, P99 is 761 ms for the retrieval tier. Retrieval was previously measured at
~40 ms single-request, so the queueing cost is visible and bounded.

**Measurement limitation:** `pool.checkedout()` read 0 at every level because it was sampled after
each sweep completed, when connections had been returned. In-flight pool depth was therefore **not
captured**; saturation is inferred from the throughput plateau, not observed directly.

## The finding that matters most

```
measured retrieval tier ceiling : 240 req/s  (~20.8M/day)
Gemini free-tier embed ceiling  : 1000 req/day = 0.0116 req/s
ratio                           : infrastructure is ~20,779x the provider ceiling
```

**The platform's concurrency ceiling is set by provider quota, not by its own infrastructure — by
roughly four orders of magnitude.** Tuning the pool or the database would change nothing about how
many users can be served. This reframes capacity planning for the stated deployment: the question is
provider tier, not application scaling.

## What remains NOT VERIFIED

| Item | Why |
|------|-----|
| End-to-end request concurrency (embed → retrieve → generate) | Embedding provider unavailable (C-3) |
| Embedding provider behaviour under parallel load | Same |
| Generation provider behaviour under parallel load | Not run, to avoid exhausting the daily budget |
| In-flight connection-pool depth | Sampling limitation above |
| Sustained/soak behaviour | Only burst sweeps of 200 requests were run |
| Behaviour at a larger corpus | 335 vectors only; HNSW unvalidated at scale |

## Verification classification

| Claim | Class |
|-------|-------|
| Retrieval tier sustains 100 concurrent at 0% errors | **Verified by execution** |
| Throughput plateau ~240 req/s | **Verified by execution** |
| Graceful latency degradation, no shedding | **Verified by execution** |
| Provider quota is the binding constraint | **Verified by execution** (arithmetic on measured values) |
| End-to-end concurrency | **NOT VERIFIED** |
| In-flight pool saturation | **NOT VERIFIED** |
