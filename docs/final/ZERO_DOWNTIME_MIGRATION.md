# Zero-Downtime Migration Procedure

**Date:** 2026-07-24 · **Runbook — not executed.** Companion to `KB_V4_MIGRATION_PLAN.md`.

## Why zero-downtime is achievable here

Three properties, all verified against the live database:

1. **Same dimension.** `text-embedding-3-small` is natively 1536, matching `vector(1536)` — v3 and
   v4 share one column and one HNSW index.
2. **Version-scoped retrieval.** `VectorStore` resolves the active version and filters
   `chunks.kb_version_id`, so v4 rows are invisible to serving until v4 is activated.
3. **Coexistence is already proven.** v1 (204 vectors) and v3 (131) live side by side today.

Consequence: **v4 is fully built and validated while v3 serves traffic.** The cutover is a flag,
not a data movement.

## Pre-flight

```bash
cd server
python -m scripts.preflight_check              # must exit 0
curl -s localhost:8000/health/ready | jq .status   # must be "up"
```

```sql
-- Expected starting state
SELECT v.version_number, v.is_active, count(e.id)
FROM kb_versions v JOIN chunks c ON c.kb_version_id = v.id
JOIN embeddings e ON e.chunk_id = c.id GROUP BY 1,2 ORDER BY 1;
--  1 | f | 204
--  3 | t | 131
--  4 | f | 131      <- built in Phase 1, inactive
```

Abort if v4 ≠ 131, if any `vector_dims(vector) ≠ 1536`, or if Gate 2 was not signed off.

## Backup (mandatory)

```bash
docker exec skills4future-db-1 pg_dump -U s4f -d skills4future \
  -t kb_versions -t chunks -t chunk_metadata -t embeddings -Fc \
  > backup_pre_v4_$(date +%Y%m%d_%H%M).dump
```

Vectors are cheap to back up (4.5 MB) and expensive to regenerate under a quota. Always take it.

## Cutover

### Step 1 — Activate v4 atomically

`ix_kb_versions_active` is a partial index on `is_active = true`; both statements must land in one
transaction so no moment exists with zero or two active versions.

```sql
BEGIN;
  UPDATE kb_versions SET is_active = false WHERE is_active = true;
  UPDATE kb_versions SET is_active = true  WHERE version_number = 4;
  -- Fail loudly rather than commit an ambiguous state
  SELECT CASE WHEN (SELECT count(*) FROM kb_versions WHERE is_active) <> 1
              THEN 1/0 END;
COMMIT;
```

### Step 2 — Switch the runtime embedding provider

```bash
# server/.env (git-ignored)
S4F_AI_EMBEDDING_PROVIDER=openai
S4F_AI_EMBEDDING_MODEL=text-embedding-3-small
S4F_DB_EMBEDDING_DIMENSION=1536      # unchanged — no schema impact
```

### Step 3 — Restart (rolling)

Between Step 1 and Step 3 the old process is configured for Gemini while v4 is active. **This window
must not serve traffic**, because a Gemini query vector against OpenAI document vectors is precisely
the cross-space comparison that produces confident nonsense.

Two safe orderings:

| Deployment | Order | Safety |
|-----------|-------|--------|
| **Rolling (preferred)** | Deploy new config to a canary that boot-validates against v4 → activate v4 → roll remaining replicas | Boot validation refuses any replica whose space ≠ active KB |
| **Maintenance window** | Drain → activate v4 → restart → verify → admit traffic | No mixed-space window at all |

Boot validation is the backstop: a replica whose runtime space does not match the active KB
**refuses to start**. A stale replica cannot silently serve cross-space results.

### Step 4 — Verify before admitting traffic

```bash
python -m scripts.preflight_check         # expect exit 0
curl -s localhost:8000/health/ready | jq '.status, .components[]'
```

Then the five required questions plus multilingual (TASK 7 harness). Expect: `answered`, correct
source in top-3, citations > 0, no abstentions attributable to retrieval.

## Rollback

**Trigger:** abstention rate up, wrong answers, citation failures, or provider instability.

```sql
BEGIN;
  UPDATE kb_versions SET is_active = false WHERE is_active = true;
  UPDATE kb_versions SET is_active = true  WHERE version_number = 3;
COMMIT;
```

```bash
# revert server/.env
S4F_AI_EMBEDDING_PROVIDER=gemini
S4F_AI_EMBEDDING_MODEL=gemini-embedding-001
# restart
```

**Recovery time: one transaction plus one restart.** No data is restored, nothing is re-embedded —
v3's 131 vectors were never touched.

⚠️ Rollback returns the platform to the Gemini quota dependency. If the rollback is caused by an
OpenAI problem, confirm Gemini has daily quota available *before* switching back, or the fix trades
one outage for another.

## Post-cutover monitoring

| Signal | Healthy | Investigate |
|--------|---------|-------------|
| `ai.query.completed` `outcome` | mostly `answered` | abstention rate above the v3 baseline |
| `retrieval_ms` | ~40 ms | sustained increase |
| `citations` | > 0 on answers | zeros |
| readiness `embedding_provider` | `up` (traffic evidence) | `degraded`/`down` |
| `ai_provider_quota_exhausted_total{provider=openai}` | 0 | any increase |

Retention: keep **v3 for ≥30 days**. It is 4.5 MB — there is no reason to hurry.

## What makes this genuinely zero-downtime

| Property | Mechanism |
|----------|-----------|
| No read outage | v3 serves until the transaction commits |
| No write outage | v4 is built offline, inactive |
| No index rebuild | Same dimension, same HNSW index |
| No mixed-space serving | One active version; boot validation refuses mismatched replicas |
| Instant rollback | v3 rows retained; one transaction |
| No data loss risk | Purely additive; backup taken regardless |

## If a future provider is NOT 1536-dimensional

None of the above holds: a different dimension cannot share the column or the index, so v3 and v4
cannot coexist, and rollback stops being a flag flip. That path requires per-space storage
(`VECTOR_SPACE_GOVERNANCE.md`, options B/C) and a genuine maintenance window. This is the strongest
practical argument for treating **1536 as the platform's embedding-space contract**.
