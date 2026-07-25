# Deployment Guide — Skills4Future (Oracle Cloud + Netlify)

End-to-end deployment for an engineer with no prior knowledge of this project. Approved architecture,
**no application changes**.

## Architecture
```
                      ┌─────────────────────────┐
   Browser  ─────────▶│  Netlify (Next.js 15)   │   static/SSR frontend
                      └───────────┬─────────────┘
                                  │ HTTPS  NEXT_PUBLIC_API_BASE_URL=https://api.<domain>/api/v1
                                  ▼
                      ┌─────────────────────────────────────────────────┐
                      │  Oracle Always-Free ARM VM (Ubuntu 24.04)        │
                      │  ┌────────┐   :443                               │
                      │  │ Caddy  │──TLS──▶ 127.0.0.1:8000               │
                      │  └────────┘                                      │
                      │  Docker network `s4f_net`:                       │
                      │   ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
                      │   │ server   │─▶│ db (pg16 │  │ ollama        │  │
                      │   │ FastAPI  │  │ +pgvector│  │ bge-m3 (embed)│  │
                      │   │ (uvicorn)│─▶│ )        │  └───────────────┘  │
                      │   │          │─▶│ cache    │                     │
                      │   │          │  │ (redis)  │   Groq Cloud (LLM)  │
                      │   └────┬─────┘  └──────────┘        ▲            │
                      │        └───────── httpx ────────────┘            │
                      │   volumes: db_data · ollama_models · backups     │
                      └─────────────────────────────────────────────────┘
```
- **Embeddings:** self-hosted **Ollama / bge-m3** (via `httpx` → `ollama:11434/api/embed`).
- **Generation:** **Groq Cloud** (via `httpx` → OpenAI-compatible `/chat/completions`), 3-model failover.
- **Vector store:** pgvector inside Postgres (persisted in `db_data`).

## Prerequisites
- Oracle Always-Free ARM VM per `ORACLE_SETUP.md` (Docker + Compose installed).
- A domain (for TLS) and DNS access.
- A Groq Cloud API key.
- A Netlify site building `client/` (see repo `netlify.toml`).

## One-command deploy
```bash
cd skills4future
cp deploy/.env.production.example server/.env && nano server/.env   # set real secrets
./deploy/production-deploy.sh --bootstrap                           # first time
```
Subsequent updates:
```bash
./deploy/update.sh
```

## What the deploy does (order)
1. Preflight (docker, compose, `server/.env` secrets present & not placeholders).
2. Build the **production** server image (`target: production` → uvicorn, non-root).
3. Start `db`, `cache`, `ollama`, `ollama-init`; wait for Ollama to pull **bge-m3** and go healthy.
4. Run Alembic migrations (gate — server won't start otherwise).
5. `--bootstrap`: embed the committed knowledge base into pgvector.
6. Start `server` + `backup`; wait for the server healthcheck (`/health/live`).
7. Run `health-check.sh` (containers + `/health`,`/live`,`/ready` + deep DB/embedding check).

## Compose invocation (under the hood)
```bash
docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --profile app up -d \
  db cache ollama ollama-init migrate server backup
```
The `client` service is **not** started on the VM (frontend is Netlify).

## Environment variables (backend, `server/.env`)
| Variable | Required | Notes |
|---|---|---|
| `S4F_DB_PASSWORD` | ✅ | strong random; also set `POSTGRES_PASSWORD` in root `.env` to match |
| `S4F_SECURITY_JWT_SECRET` | ✅ | 64+ random chars |
| `GROK_API_KEY` | ✅ | Groq Cloud key; `GROK_BASE_URL=https://api.groq.com/openai/v1` |
| `S4F_SECURITY_CORS_ALLOW_ORIGINS` | ✅ | JSON list incl. the Netlify origin |
| `S4F_AI_GENERATION_CHAIN` | ✅ | `grok:llama-3.1-8b-instant,grok:llama-3.3-70b-versatile,grok:openai/gpt-oss-120b` |
| Ollama embedding override | (compose) | `S4F_AI_EMBEDDING_PROVIDER=ollama`, `bge-m3`, dim `1024` — set in compose, keep it |

Frontend (Netlify): `NEXT_PUBLIC_API_BASE_URL=https://api.<domain>/api/v1`, `NEXT_PUBLIC_ENVIRONMENT=production`.

## Post-deploy validation
```bash
curl -s https://api.<domain>/api/v1/health
ADMIN_EMAIL=admin@skills4future.local ADMIN_PASSWORD=... ./deploy/health-check.sh
```
Then open the Netlify site, log in, ask one starter question → expect a grounded, cited answer.

## Rollback
- Code/image: `./deploy/rollback.sh --code <git-ref>`
- Data: `./deploy/rollback.sh --data --yes` (newest DB backup)

See `OPERATIONS_RUNBOOK.md`, `BACKUP_RECOVERY.md`, `MONITORING_GUIDE.md`, `TROUBLESHOOTING.md`.
