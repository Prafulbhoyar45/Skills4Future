# Performance Budgets (Phase 2.8 — SRS NFR-2/NFR-3)

Measured in staging against a running instance. Numeric SLA targets are **[TBC — OI-3]**.

| Metric | Budget (TBC) | Tool |
|--------|--------------|------|
| API latency (non-chat) p95 | < 300 ms | `loadtest.py` |
| Streaming first-token | < 3–5 s | manual/SSE probe |
| Retrieval (filtered ANN) p95 | < 150 ms | DB EXPLAIN / server metrics |
| Embedding throughput | provider-bound | provider metrics |
| Startup time | < 5 s | container healthcheck timing |
| DB query p95 | < 50 ms | `pg_stat_statements` |
| Frontend bundle (first load JS) | < 250 KB gz | `next build` output |
| LCP | < 2.5 s | Lighthouse (staging) |
| TTI | < 3.5 s | Lighthouse (staging) |

> These are verification budgets, not architectural optimizations (Phase 2.8 forbids the latter).
