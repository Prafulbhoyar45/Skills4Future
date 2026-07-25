# Deployment Qualification — Final (Gate 1)

**Date:** 2026-07-25 · Environment: Docker engine linux, kernel 6.6.87.2-microsoft-standard-WSL2,
engine 29.6.1. Containers are genuinely Linux; host is WSL2, not bare-metal Linux (host-level
systemd/GPU/SELinux remain NOT VERIFIED).

## Clean environment

```
docker compose down -v --remove-orphans        # containers + volumes + networks
docker volume rm (all skills4future_*)          # → 0 volumes
docker rmi skills4future-server/client + pgvector/redis   # → 6 layers removed
```
Verified: `containers=0 volumes=0`, app images deleted.

## Deploy from nothing

```
docker compose --profile app up -d --build
```

| Check | Result | Evidence |
|-------|:------:|----------|
| Docker image build | ✅ | client + server built from source |
| Network creation | ✅ | `skills4future_s4f_net` (bridge) |
| Volume creation | ✅ | db_data, ollama_models, backups |
| Database | ✅ healthy | — |
| Cache | ✅ healthy | — |
| **Alembic (automatic)** | ✅ | `migrate-1` ran 3 upgrades → `Exited (0)`; server gated on it |
| Ollama | ✅ healthy | — |
| **bge-m3 automatic pull** | ✅ | `ollama-init: bge-m3 ready` |
| Backend | ✅ healthy | boot validation all-pass |
| Frontend | ✅ | Up, HTTP 200 (Gate 6) |
| **Readiness** | ✅ | `overall=up`, 6/6 components |
| Knowledge bootstrap | ✅ | see BOOTSTRAP_EXECUTION_REPORT (Gate 2) |

**Wall time (build+up, images cached): 122s.** Migration auto-ran on the empty volume:
```
migrate-1 | Running upgrade 5bd5efa1c2af -> bee1511f3dc8, ADR-015
migrate-1 | Running upgrade bee1511f3dc8 -> 45f75f9e21cd, C-1 single-active invariant
migrate-1 | Running upgrade 45f75f9e21cd -> 6290a431c4ac, ADR-016 per-space storage
skills4future-migrate-1  Exited (0)
```

Readiness on the freshly-bootstrapped deployment:
```
HTTP 200 overall=up
  configuration up · database up · embedding_provider up · generation_provider up
  knowledge_base up (version 833e92ec: 60 chunks, 60 embeddings) · vector_search up
```

## Deployment defects found and fixed (all: Deployment class unless noted)

| ID | Defect | Class | Fix |
|----|--------|-------|-----|
| DEF-1 | bootstrap script absent from stale image | Deployment | resolved by mandated rebuild |
| DEF-2 | server image lacked `pypdf` | Deployment | Dockerfile installs `.[dev,ingestion-pdf]` |
| DEF-3 | loader stages defaulted to website connector | Deployment (script) | `bootstrap_kb.sh` passes `--source pdf` to all stages |
| DEF-4 | loader embed wrote to 1536 col | App (minimal, latent) | route by width via `vector_column_for` |
| DEF-5 | publish left ADR-015 space columns NULL | App (minimal, latent) | stamp space from stored vectors at publish |
| DEF-6 | bootstrap service forced `benchmark` profile w/o keys | Deployment | use `development` (self-hosted embed has no quota) |
| DEF-7 | `ops/restore.sh` failed on MSYS host (path + SIGPIPE) | Deployment (ops) | stage in-container, wrap paths in `sh -c` |

None touches architecture, LangGraph, retrieval design, prompts or the vector-store *design*. DEF-4/5
are the write-side counterpart of the already-ratified ADR-016 read-side routing.

## Status: PASS (with the documented credential + bootstrap steps)

A clean deployment is reproducible: `git clone → cp .env → supply credential → up -d → bootstrap`.
Regression: 235 tests pass, ruff clean, mypy 113 (≤ baseline 115).
