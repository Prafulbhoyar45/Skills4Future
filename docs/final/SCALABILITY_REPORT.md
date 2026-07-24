# Scalability Report

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Measured today

| Metric | Value |
|--------|-------|
| Retrieval (current corpus) | **~1.7 ms** in-database; ~46 ms end-to-end including embedding |
| Concurrency | **20 parallel requests / 458 ms**, all HTTP 200 |
| Memory | **165 MB** RSS |
| Corpus | 131 chunks / 131 vectors active (335 vectors across all KB versions) |
| Database | 14 MB |
| Connection pool | size 10 + overflow 20, `pool_timeout` 30 s, `pool_recycle` 1800 s, `statement_timeout` 30 s |

## Vector search scaling — the honest position
At **335 vectors** the optimiser correctly prefers a sequential scan (cost 17 vs 798; forcing the
index costs 195 ms versus 1.7 ms). The HNSW index is **functional but not yet economical**.

**The crossover point has not been measured.** Production behaviour at 10⁵–10⁶ vectors is therefore
**unknown**, and no figure is invented here. This is the single largest unquantified scalability risk.
**Recommendation:** benchmark with a synthetic corpus at 10k / 100k / 1M vectors, recording
`idx_scan`, recall@k and p95 latency. **Effort:** 2–3 days. **Priority:** P1.

## Known ceilings
* **Provider quota is the binding constraint today** — a Groq rate-limit incident (HTTP 429) degrades
  answering to abstention, and without a circuit breaker each request pays ~4.4 s.
* Embedding throughput measured at **1.25 vectors/s** on the free tier — ingestion, not serving, is
  the bottleneck for corpus growth.
* No load-test harness exists; sustained throughput and CPU saturation remain unmeasured.
