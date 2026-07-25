# Disaster Recovery Plan — v1.0.0

## Objectives (recommended targets)
- **RPO:** ≤ 24 h (daily DB backup) — tighten with WAL archiving / managed-Postgres PITR.
- **RTO:** ≤ 1 h (rebuild from images + restore latest dump).

## Failure scenarios & recovery
| Scenario | Recovery |
|---|---|
| **Server container crash** | `restart: unless-stopped` auto-recovers; else `up -d --force-recreate server`. |
| **DB loss/corruption** | Restore latest `pg_dump` (BACKUP_RESTORE_GUIDE) → `migrate` → `up server`. |
| **Vector store loss** | Restored with the DB (pgvector lives in Postgres). If only embeddings lost, re-ingest KB via `bootstrap`. |
| **Generation provider outage / quota** | Circuit breaker fails over across the configured chain; if all targets down, honest "service unavailable" message (never a KB-miss). Add a local Ollama generation target for zero-quota fallback. |
| **Embedding provider (Ollama) down** | Retrieval degrades → readiness reflects it; recover Ollama, re-pull bge-m3 (`ollama pull bge-m3`). |
| **Full host loss** | Provision new host → deploy release images → restore DB dump → re-pull models → verify. |
| **Secret compromise** | Rotate in vault → recreate services → invalidate JWTs (users re-login) → rotate provider/WhatsApp keys. |

## DR drill (quarterly, recommended)
Restore the latest dump to a scratch environment, run the post-deploy verification checklist, record RTO. Currently **documented, not yet drilled** in this environment.
