# Ollama Deployment Guide

**Date:** 2026-07-24 · Self-hosted embeddings as part of the production platform.

## For the operator: the whole procedure

```bash
git clone <repo> && cd skills4future-chat-agent
docker compose --profile app up -d
```

That is the entire installation. **End users never install Ollama, pull a model, or run any
embedding command.** The `ollama-init` service pulls `bge-m3` into a named volume on first start;
the backend does not start until the model is present.

## Services

```
frontend (client)  ──►  backend (server)  ──►  postgres + pgvector
                              │
                              └────────────►  ollama  ──►  bge-m3
                              │
                              └────────────►  generation provider (Groq / Claude / OpenAI)
```

| Service | Image | Purpose |
|---------|-------|---------|
| `db` | `pgvector/pgvector:pg16` | PostgreSQL 16 + pgvector |
| `cache` | `redis:7-alpine` | cache tier |
| **`ollama`** | `ollama/ollama:latest` | **self-hosted embeddings** |
| **`ollama-init`** | `ollama/ollama:latest` | **one-shot: pulls bge-m3, then exits** |
| `server` | built from `./server` | FastAPI backend |
| `client` | built from `./client` | Next.js frontend |

## The health check is the important part

```yaml
ollama:
  healthcheck:
    test: ["CMD-SHELL", "ollama list | grep -q bge-m3 || exit 1"]
    interval: 10s
    retries: 60          # first pull of bge-m3 (~1.2 GB) can take minutes
    start_period: 30s
```

It reports healthy only once **the model is actually pulled** — not merely when the daemon answers.
Combined with:

```yaml
server:
  depends_on:
    ollama:
      condition: service_healthy
```

…the backend cannot start against an Ollama that has no embedding model. Without this, the service
would boot, fail every embedding call, and abstain on every question — the failure this platform
already experienced with a cloud provider.

## Configuration

Set in `docker-compose.yml`, so a stock `docker compose up -d` is correct with no edits:

```yaml
S4F_AI_EMBEDDING_PROVIDER: ollama
S4F_AI_EMBEDDING_MODEL:    bge-m3
S4F_AI_OLLAMA_BASE_URL:    http://ollama:11434   # compose service name
S4F_DB_EMBEDDING_DIMENSION: "1024"
S4F_DB_DISTANCE_METRIC:     cosine
```

`S4F_AI_OLLAMA_BASE_URL` defaults to `http://ollama:11434` in application settings too, so the
compose network resolves it on any Linux host without host-specific configuration.

There is **no API key** — the security boundary for a self-hosted provider is network reachability,
not a credential. Boot validation knows this: `KEYED_EMBEDDING_PROVIDERS` excludes `ollama`, so a
correct configuration is not failed for a missing key that cannot exist.

## Model persistence

```yaml
volumes:
  ollama_models:   # bge-m3 persists here; pulled once by ollama-init
```

Restarts do not re-download the model. `ollama-init` is idempotent — re-running is a no-op.

## Resource guidance

Measured on the validation host (GPU-backed, model resident ~664 MB):

| Concurrency | Embedding P50 | Throughput | Errors |
|------------:|--------------:|-----------:|-------:|
| 1 | 431 ms | 2.1 rps | 0% |
| 25 | 830 ms | 20.4 rps | 0% |
| 100 | 907 ms | 24.9 rps | 0% |

Throughput saturates ~25 rps on a single container. **This is the scaling lever the migration
bought:** capacity is now a deployment decision (more replicas, more GPU) rather than a vendor quota
that a free tier cannot exceed at any price.

CPU-only hosts will be substantially slower — bge-m3 is a 568M-parameter model. Provision GPU for
production, or scale replicas horizontally behind the compose network.

## Operational verification

```bash
docker compose ps                                     # ollama healthy
curl -s localhost:11434/api/tags | grep bge-m3        # model present
curl -s localhost:8000/health/ready | jq '.components[]'
```

Readiness includes an `embedding_provider` component whose probe checks the model is pulled
(`_probe_ollama_models`), so a missing model surfaces as NOT READY rather than as failed queries.

## What did not change

Generation providers (Groq / Claude / OpenAI) are untouched. Only the embedding provider moved
in-house.
