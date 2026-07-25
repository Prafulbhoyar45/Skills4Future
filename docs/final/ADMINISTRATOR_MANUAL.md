# Administrator Manual — v1.0.0

## Access
Administrators see **Analytics** and **My Learning** links (RBAC-gated; the server enforces the role — non-admins get `/forbidden`).

## Analytics (`/analytics`)
Real, stored data only; unstored metrics show "No data available yet" (never fabricated). Sections: Overview, Language, Chat type, Providers, Knowledge Base (top sources / questions), User activity, **System health**, **Channels** (web/WhatsApp), **LMS** status, **WhatsApp** status. Date filter: Today / 7d / 30d / All.

## System health
`/analytics/health` (in the dashboard) shows DB, vector store, KB version, embedding provider (Ollama/bge-m3), and the LLM circuit-breaker state — no generation cost.

## Providers & models
`/admin` shows provider status. Change generation via `S4F_AI_CHAT_MODEL` / `S4F_AI_GENERATION_CHAIN` (recreate). Failover + circuit breakers are automatic.

## Knowledge Base
Governed KB versions with per-space embeddings; (re)ingest via the `bootstrap` profile; rollback supported. Never hot-swap the embedding model against an existing KB (space mismatch).

## Channels
- **WhatsApp:** set `WHATSAPP_*` secrets → channel activates; status panel shows connection/webhook/phone.
- **LMS:** set `S4F_LMS_PROVIDER` to a real connector → My Learning populates; default `null` shows honest empty states.

## Operations
See OPERATIONS_RUNBOOK, BACKUP_RESTORE_GUIDE, DISASTER_RECOVERY_PLAN.
