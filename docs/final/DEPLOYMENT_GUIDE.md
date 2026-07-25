# Deployment Guide

**Date:** 2026-07-24 · Skills4Future AI Assistant.

## Prerequisites

* Docker Engine 24+ with Compose v2 (validated on engine 29.6.1, Linux containers)
* ~15 GB disk (ollama image 8 GB, client 1.86 GB, server 688 MB, bge-m3 1.2 GB)
* A generation-provider API key (Groq / OpenAI / Claude) — **required**, see D-3 below
* GPU strongly recommended; all published latency figures are GPU-backed

## Deployment

```bash
git clone <repo> && cd skills4future-chat-agent

cp .env.example .env                 # ports, database, backup schedule
cp server/.env.example server/.env   # application config
echo "GROK_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxx" >> server/.env   # REQUIRED

docker compose --profile app up -d
```

The backend **will not start** without a generation credential. That is deliberate:

```
BootValidationError: generation provider 'grok' has no API credential configured
ERROR:    Application startup failed. Exiting.
```

A working key cannot be committed to a repository, so this step cannot be automated away.

## First-time knowledge bootstrap

A brand-new database has no knowledge base. Run once:

```bash
docker compose --profile bootstrap run --rm kb-bootstrap
```

See `BOOTSTRAP_GUIDE.md`. Idempotent — a no-op if an active KB version already exists.

## Startup order (enforced by compose, not by documentation)

```
db (healthy) ─┐
cache (healthy) ─┤
ollama (healthy — only once bge-m3 is pulled) ─┤
migrate (alembic upgrade head → Exited 0) ─────┴─► server ─► client
```

`server` declares `migrate: condition: service_completed_successfully`, so a failed migration means
the backend never starts.

## Verification

```bash
docker compose ps
curl -s localhost:${SERVER_PORT:-8000}/api/v1/health/ready | jq '.status, .components[]'
```

Expected — verified by execution:
```
overall=up
  configuration up · database up · embedding_provider up · generation_provider up
  knowledge_base up (131 chunks, 131 embeddings) · vector_search up
```

Note the health routes are under `/api/v1/` — `/health/ready` at the root returns 404.

## Ports

All configurable in `.env`: `CLIENT_PORT` 3000 · `SERVER_PORT` 8000 · `DB_PORT` 5432 ·
`CACHE_PORT` 6379 · `OLLAMA_PORT` 11434.

## What is self-hosted

Embeddings run in the `ollama` service (bge-m3, Embedding Space Contract v2) — **no cloud embedding
API, no embedding quota**. Only generation uses an external provider.
