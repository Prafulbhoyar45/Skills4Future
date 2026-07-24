# Backup, Restore & Disaster Recovery Guide (Steps 10)

## 1. What is backed up
| Asset | Mechanism | RPO | RTO target |
|-------|-----------|-----|-----------|
| PostgreSQL (knowledge, vectors, audit, versions) | PITR (WAL) + nightly logical dump | ≤ 5 min | ≤ 1 h |
| Knowledge blobs | Object-store versioning + cross-region replication | near-zero | ≤ 30 min |
| Ingestion store / checkpoints | Object-store snapshot of `$OUT` | per pipeline run | resume from checkpoint |
| Secrets | Vault's own backup/replication | n/a | vault DR |

## 2. Restore procedures (Step 10 verification checklist)
Run these as a scheduled **DR drill** and record pass/fail — do not assume.

| Drill | Procedure | Pass criteria |
|-------|-----------|---------------|
| **Database restore** | PITR to a scratch instance; or `pg_restore` nightly dump | schema+rows intact; `alembic current` matches |
| **Knowledge restore** | Restore blobs from object-store version | checksums match manifest; `validate` clean |
| **Vector rebuild** | From restored chunks: `embed`→`index`→`verify` | vectors == chunks; 0 orphans; dim=1536 |
| **Publication rollback** | Re-publish prior `kb_version_id` | prior version `is_active=true`, others archived; audit entry written |
| **Checkpoint recovery** | Kill pipeline mid-`embed`; re-run `embed` | resumes from checkpoint; 0 duplicate vectors |
| **Rollback (app)** | Redeploy previous image + `alembic downgrade` if needed | `/health/ready` green; smoke query passes |

## 3. Immutability & safety
Knowledge versions are immutable (only `is_active` flips), so rollback never mutates content — it
re-activates a prior version. Vectors are always rebuildable from chunks; chunks from registered
documents; documents from the content-addressed store. No destructive step is required to recover.

## 4. DR ownership
DB DR → platform SRE; knowledge/vector DR → knowledge ops; both drills scheduled quarterly with
results recorded in the ops log.
