# Backup & Restore Guide — v1.0.0

## What to back up
1. **Postgres** (all operational + KB data + pgvector embeddings) — the primary asset.
2. **Environment/secrets** — from the vault (never from `.env` files).
3. **Ollama models** (bge-m3) — re-pullable, optional to back up.

## Database backup (compose `backup` profile)
```
docker compose run --rm backup            # pg_dump → ./ops/backups/<timestamp>.dump
# or manually:
docker exec skills4future-db-1 pg_dump -U s4f -Fc skills4future > backup.dump
```
Schedule daily (cron/CI) + retain per policy; store off-host (object storage).

## Restore
```
docker compose up -d db
docker exec -i skills4future-db-1 pg_restore -U s4f -d skills4future --clean --if-exists < backup.dump
docker compose run --rm migrate           # reconcile schema (idempotent)
docker compose up -d server
```
Verify: `/health/ready` 200; `/analytics/health` vector store `ok` (embeddings restored); a KB question returns citations.

## Notes
- pgvector data is in the same DB → a single `pg_dump` captures KB chunks + embeddings + chat history + analytics.
- Uploaded Ask-PDF documents are ephemeral (in-memory workspace) — intentionally NOT backed up.
