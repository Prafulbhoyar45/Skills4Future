# First Deployment

**Date:** 2026-07-24 · The exact sequence for a brand-new server, with expected output.

## 1 · Clone and configure

```bash
git clone <repo> && cd skills4future-chat-agent
cp .env.example .env
cp server/.env.example server/.env
```

## 2 · Supply the generation credential — REQUIRED

```bash
echo "GROK_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxx" >> server/.env
```

Never place a key in `.env.example` or any tracked file. `server/.env` is git-ignored (verified).

## 3 · Start

```bash
docker compose --profile app up -d
```

First run pulls ~10 GB and builds two images. The `ollama` health check waits for bge-m3
(~1.2 GB) and retries for up to 10 minutes — this is expected, not a hang:

```
ollama-init-1 | pulling daec91ffb5dd: 100% ▕████▏ 1.2 GB/1.2 GB
ollama-init-1 | bge-m3 ready          Exited (0)
```

## 4 · Bootstrap the knowledge base (first deployment only)

```bash
docker compose --profile bootstrap run --rm kb-bootstrap
```

## 5 · Confirm

```bash
docker compose ps
curl -s localhost:8000/api/v1/health/ready | jq .status     # expect "up"
```

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `BootValidationError: ... no API credential configured` | step 2 skipped | add the key to `server/.env` |
| `Bind for 0.0.0.0:3000 failed` | host port in use | set `CLIENT_PORT` in `.env` |
| `migrate` in `Exited (1)` | migration failed | `docker compose logs migrate`; backend stays down by design |
| `ollama` never healthy | model pull failed | `docker compose logs ollama-init` |
| `knowledge_base down` in readiness | bootstrap not run | run step 4 |
| `password authentication failed` | `POSTGRES_PASSWORD` changed after the volume was created | see `OPERATIONS_RUNBOOK.md` |
| `/health/ready` 404 | wrong path | use `/api/v1/health/ready` |
