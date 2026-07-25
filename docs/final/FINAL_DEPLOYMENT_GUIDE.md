# Final Deployment Guide — v1.0.0

## Environments
`development` · `testing` · `staging` · `production` — selected by `S4F_ENVIRONMENT`. Each reads its OWN secret variables; production secrets are vault-injected (never files).

## Prerequisites
- Docker + Docker Compose (Linux host / WSL2).
- Postgres 16 + pgvector, Redis, Ollama (all in compose) — or managed equivalents in prod.
- A generation provider key (Groq/OpenAI/Gemini) with **production-adequate quota** (the free tier's per-model daily cap is not production-viable — see RELEASE_NOTES).

## Steps
1. Provision secrets in the vault/CI (JWT signing key, DB password, generation API key(s), optional WhatsApp `WHATSAPP_*`, `S4F_LMS_PROVIDER`).
2. `docker compose build` → `up -d db redis ollama` → `run --rm migrate` → `up -d server`.
3. Bootstrap the KB (`bootstrap` profile) if empty.
4. Deploy the client (`next build && next start`, or static host) with `NEXT_PUBLIC_API_BASE_URL` → the API.
5. Verify: `/health/ready` 200; log in as admin → `/analytics` (health all `ok`).

## Post-deploy verification checklist
- [ ] `/api/v1/health/ready` → 200
- [ ] Admin `/analytics/health` → DB/vector/KB/embedding all `ok`
- [ ] A KB question returns a grounded, cited answer
- [ ] Injection attempt → refused
- [ ] (If configured) WhatsApp webhook verifies; (If connected) LMS returns data

## Rollback
Immutable images are tagged per release; roll back by redeploying the prior tag + running matching migrations. Embedding-space governance allows KB rollback (per-space vectors coexist).
