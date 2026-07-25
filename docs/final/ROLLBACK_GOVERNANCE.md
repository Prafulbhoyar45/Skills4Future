# Rollback Governance

**Date:** 2026-07-24 · Verified by execution against the live database.

## Guarantee

> While the target version shares the active version's **embedding space dimension**, rollback is a
> single transaction plus a restart. No data is restored and nothing is re-embedded.

## Proof

Executed today against production data — v3 → v1 → v3 inside one transaction, so no intermediate
state was ever committed:

```
rollback preserved     PASS   v3 -> v1 -> v3 within one transaction (v1 retains its 204 vectors)
final state restored   PASS   active=v3, 335 embeddings
```

This works because v1 (204 vectors) and v3 (131) have coexisted in one table and one HNSW index
since before this work began. Rollback is not new machinery — it is the property the schema already
had, now named and tested.

## Procedure

```sql
BEGIN;
  UPDATE kb_versions SET is_active = false WHERE is_active = true;
  UPDATE kb_versions SET is_active = true  WHERE version_number = :target;
  SELECT CASE WHEN (SELECT count(*) FROM kb_versions WHERE is_active) <> 1 THEN 1/0 END;
COMMIT;
```

```bash
# server/.env — MUST match the target version's embedding space
S4F_AI_EMBEDDING_PROVIDER=gemini
S4F_AI_EMBEDDING_MODEL=gemini-embedding-001
# restart
```

**Recovery time:** one transaction + one restart.

## The critical rule

> **Rolling back the KB version and rolling back the runtime provider are one operation.**

Do one without the other and the runtime occupies a different space than the active KB. The platform
now refuses that state rather than serving it:

| Order | What happens |
|-------|--------------|
| KB rolled back, config not | Boot validation FATAL; running processes raise `IncompatibleEmbeddingSpaceError`; readiness DOWN |
| Config rolled back, KB not | Same — refused at all three layers |
| Both, together | ✅ correct |

A half-completed rollback is loud and safe, not silent and wrong. That is the whole point of
ADR-015.

## Pre-rollback checks

```sql
-- 1. Target retains its vectors, and its space is recorded
SELECT version_number, embedding_space_id, embedding_dimension,
       (SELECT count(*) FROM chunks c JOIN embeddings e ON e.chunk_id = c.id
         WHERE c.kb_version_id = v.id) AS vectors
FROM kb_versions v WHERE version_number = :target;

-- 2. Target dimension == current column width, or this is NOT a flag flip
SELECT format_type(atttypid, atttypmod) FROM pg_attribute
 WHERE attrelid = 'embeddings'::regclass AND attname = 'vector';
```

Abort if the target has no vectors, has no recorded space, or its dimension differs from the column.

⚠️ **Rolling back to a Gemini space restores the Gemini quota dependency.** If the rollback is caused
by an OpenAI problem, confirm Gemini has daily quota available first — otherwise the fix trades one
outage for another. This is not hypothetical: the 2026-07-24 outage was exactly that quota running
out.

## Cross-dimension rollback is NOT a flag flip

If a future version uses a different dimension (Contract v2), the old and new vectors cannot share a
column or index. Rollback then requires restoring storage and rebuilding an index — a migration with
downtime, not a transaction.

**Mitigation:** stay within Platform Embedding Contract v1 (1536/cosine). Every 1536-capable vendor
keeps rollback instant.

## Retention

| Version | Keep | Rationale |
|---------|------|-----------|
| Active | indefinitely | serving |
| Previous | **≥30 days** after cutover | rollback target |
| Older | archive after two superseding versions | 4.5 MB total — no pressure to prune |

Current: v1 (204 vectors) and v3 (131) retained; total `embeddings` table 4,504 kB. Retention is
essentially free, so favour keeping versions over reclaiming space.

## Post-rollback verification

```bash
python -m scripts.preflight_check                # expect exit 0
curl -s localhost:8000/health/ready | jq .status # expect "up"
```

Then confirm `embedding_space_compatible pass` in the startup log, and that
`ai.query.completed` records show the expected `embedding_space_id` and `kb_version_id`.
