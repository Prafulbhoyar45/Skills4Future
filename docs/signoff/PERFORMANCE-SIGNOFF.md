# Performance Sign-off — RC1 (SRS NFR-2/NFR-3)

Budgets defined in `evaluation/perf/thresholds.md`; harness `evaluation/perf/loadtest.py`.
Numeric SLA targets **[TBC OI-3]**. Measurements require a **running instance in staging** and are
therefore **DEFERRED to the staging validation run** (not offline-measurable).

| Metric | Budget (TBC) | Measured | Status |
|--------|--------------|----------|--------|
| API latency p95 (non-chat) | < 300 ms | — | DEFERRED (staging) |
| Streaming first-token | < 3–5 s | — | DEFERRED |
| Retrieval p95 | < 150 ms | — | DEFERRED |
| Startup time | < 5 s | — | DEFERRED |
| DB query p95 | < 50 ms | — | DEFERRED |
| Frontend first-load JS | < 250 KB gz | — | DEFERRED (`next build`) |
| LCP / TTI | < 2.5 s / < 3.5 s | — | DEFERRED (Lighthouse) |
| Concurrent users (peak) | per SRS R8 | — | DEFERRED (load test) |

**Recommendation:** CONDITIONAL SIGN-OFF — budgets + harness ready; execute the staging performance
run and record results before Full GO.
