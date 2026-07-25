# PAT-3 · Provider-Backed Concurrency Validation

**Date:** 2026-07-24 · **Status: ❌ NOT VERIFIED**

## Requirement

Run 1 / 10 / 25 / 50 / 100 concurrent users **using the real embedding provider**, capturing P50,
P95, P99, throughput, error rate, provider failures, database pool, and embedding / retrieval /
generation latency separately.

## Result

**NOT VERIFIED.** PAT-3 mandates the real embedding provider; it is quota-exhausted (PAT-1). A
concurrency sweep cannot be run against a provider that rejects every request, and substituting
vectors is prohibited.

| Required metric | Status |
|-----------------|:------:|
| P50 / P95 / P99 (provider-backed) | **NOT VERIFIED** |
| Throughput (provider-backed) | **NOT VERIFIED** |
| Error rate (provider-backed) | **NOT VERIFIED** |
| Provider failures under concurrency | **NOT VERIFIED** |
| **Embedding latency** | **NOT VERIFIED** |
| **Generation latency under concurrency** | **NOT VERIFIED** |
| Retrieval latency | measured — see below, *not* provider-backed |
| Database pool | measured — see below |

## What was measured previously, and why it does not satisfy PAT-3

A concurrency sweep of the **provider-independent tier** (space guard → active-version resolution →
pgvector ANN → SQLAlchemy pool) was executed with a pre-computed query vector:

| Concurrency | P50 | P95 | P99 | Throughput | Errors |
|------------:|----:|----:|----:|-----------:|-------:|
| 1 | 48.02 ms | 50.64 | 52.12 | 20.7 rps | 0.00% |
| 10 | 50.53 ms | 77.16 | 84.33 | 181.8 rps | 0.00% |
| 25 | 73.37 ms | 256.18 | 266.78 | 243.4 rps | 0.00% |
| 50 | 165.10 ms | 361.18 | 424.98 | 240.5 rps | 0.00% |
| 100 | 317.14 ms | 586.39 | 760.84 | 238.5 rps | 0.00% |

Zero errors at every level; throughput plateaus at ~240 rps around concurrency 25 (the
30-connection pool), then degrades in latency rather than shedding requests.

**This does not satisfy PAT-3**, because the pre-computed vector is exactly the substitution PAT-2
and PAT-3 prohibit. It is reported here only so the certification record is complete, and it is
classified as **retrieval-tier evidence**, not provider-backed evidence.

## Generation concurrency — deliberately not run

Groq enforces a per-model daily token budget. A 100-concurrent generation sweep would consume it and
reproduce the outage this platform has already suffered twice. The acceptance board does not create
the incident it is auditing. Recorded as a judgement, not as a measurement.

## Measurement limitation carried forward

`pool.checkedout()` read 0 at every level because it was sampled after each sweep, once connections
were returned. **In-flight pool depth was never observed**; saturation is inferred from the
throughput plateau.

## What the retrieval-tier numbers do establish

```
measured retrieval-tier ceiling : 240 req/s  (~20.8M/day)
Gemini free-tier embed ceiling  : 1000 req/day = 0.0116 req/s
ratio                           : ~20,779x
```

The platform's own infrastructure is not the constraint — the provider tier is, by roughly four
orders of magnitude. Capacity planning for a real deployment must therefore be done against the
purchased provider quota, and PAT-3 must be re-run against that quota once it exists.

| Claim | Class |
|-------|-------|
| Provider-backed concurrency at 1/10/25/50/100 | **NOT VERIFIED** |
| Embedding + generation latency under load | **NOT VERIFIED** |
| Retrieval tier: 0% errors to 100 concurrent | Verified by execution — **does not satisfy PAT-3** |
| In-flight pool saturation | **NOT VERIFIED** |
