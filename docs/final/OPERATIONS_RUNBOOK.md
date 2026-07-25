# Operations Runbook — v1.0.0

## Start / Stop / Restart
- **Start:** `docker compose up -d db redis ollama && docker compose run --rm migrate && docker compose up -d server`
- **Stop:** `docker compose stop server` (or `down` to remove).
- **Restart server (code change):** `docker compose build server && docker compose up -d --force-recreate server`.
- **Restart (config/env change):** env is read at container start → `up -d --force-recreate server` (a plain `restart` does NOT re-read env_file).

## Health monitoring
- Liveness `GET /api/v1/health/live`; readiness `GET /api/v1/health/ready`.
- Deep health (admin) `GET /api/v1/analytics/health` → backend/DB/vector store/KB version/embedding/LLM breaker.
- Container: `docker ps` (HEALTHCHECK status), `docker logs skills4future-server-1`.

## Rotate secrets / tokens
- Update the secret in the vault/CI → `up -d --force-recreate server`. JWT-secret rotation invalidates existing tokens (users re-login).
- WhatsApp token/app-secret: update `WHATSAPP_*` → recreate.

## Update models / embeddings / KB
- **Generation model:** set `S4F_AI_CHAT_MODEL` / `S4F_AI_GENERATION_CHAIN` → recreate. (Groq enforces a per-model daily token cap; use a paid tier or add a local Ollama generation target for durability.)
- **Embeddings:** changing the embedding model changes the embedding SPACE — requires a new KB version reindex (governed by embedding-space contracts). Do NOT hot-swap the embedder against an existing KB.
- **Knowledge Base:** run the `bootstrap` profile to (re)ingest; KB versioning + per-space vectors allow instant rollback.

## Investigate failures
- **"not in the knowledge base" on a known-good query:** check the generation provider — a provider outage now surfaces the honest "temporarily unable" message; confirm quota/breaker via `/analytics/health` (LLM breaker) and provider status. (See the generation-quota RCA.)
- **Chunk 404 / broken frontend:** corrupted `.next` (mixed prod build under `next dev`) → clear `.next`, restart dev server.
- **Webhook 403 (WhatsApp):** signature/verify-token mismatch — check `WHATSAPP_APP_SECRET` / `WHATSAPP_VERIFY_TOKEN`.

## Recover services
`docker compose up -d --force-recreate <service>`; `server` has `restart: unless-stopped`. DB/vector recovery → BACKUP_RESTORE_GUIDE / DISASTER_RECOVERY_PLAN.
