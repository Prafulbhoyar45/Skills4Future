# Vector Search Validation (WS2)

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Conclusion: **the planner is correct. No configuration change is justified.**

The audit flagged `ix_embeddings_vector_hnsw` with `idx_scan = 0`. Investigation shows this is
**correct optimiser behaviour at the current dataset size**, and — importantly — the index is
**functional**, which the audit could not previously confirm.

## Evidence

### Dataset and index size
```
embeddings: est_rows = 335 · table = 48 kB · ix_embeddings_vector_hnsw = 1536 kB
```
The HNSW index is **32× larger than the table it indexes**.

### Plan A — default (seqscan enabled)
```
Sort (cost=16.19..17.03) Sort Method: top-N heapsort  Memory: 25kB
  -> Seq Scan on embeddings (cost=0.00..10.19 rows=335)
Execution: ~1.7 ms
```

### Plan B — `SET enable_seqscan = off` (forcing the index)
```
Index Scan using ix_embeddings_vector_hnsw (cost=770.51..798.70 rows=335)
  (actual time=0.502..0.533 rows=6)
Execution Time: 195.561 ms
```

## Interpretation

| Question | Answer |
|----------|--------|
| Is the index broken or misconfigured? | **No.** When forced, it is selected and returns correct results — `m=16, ef_construction=64, vector_cosine_ops` all present. |
| Why is it not chosen? | Estimated cost **17 vs 798** — a **47× difference**. Scanning 335 rows costs less than descending a graph index that is 32× the table size. |
| Does forcing it help? | **No — it is 100× worse end-to-end**: 195 ms versus 1.7 ms, dominated by loading the 1.5 MB index. |
| Should we force it? | **No.** Per the brief ("do not force index usage unless justified"), forcing would degrade production latency today. |

## What this changes about the audit finding
The audit's concern was that vector performance was *unvalidated*. It is now **partially validated**:
the index is proven functional and the planner decision is proven economically correct. What remains
unmeasured is behaviour at production scale (10⁵–10⁶ vectors), where the crossover flips and the
index becomes essential. **That benchmark is still open** and requires a synthetic corpus; it was not
fabricated here. **Effort:** 2–3 days. **Priority:** P1.

## Recommendation
Take **no action now**. Add a scale benchmark to the release process, and re-check `idx_scan` once the
corpus exceeds roughly 10k vectors — the point at which the planner should begin choosing the index.
