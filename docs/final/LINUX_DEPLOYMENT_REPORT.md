# Linux Deployment Report

**Date:** 2026-07-24 · **Board:** Enterprise Release Board · Every statement below is execution
output.

## Environment — stated honestly first

| Property | Value |
|----------|-------|
| Docker engine OS | **linux** |
| Kernel | `6.6.87.2-microsoft-standard-WSL2` |
| Engine version | 29.6.1 |
| Storage driver | overlayfs |
| Host | Windows, Docker Desktop / WSL2 |

**This is a Linux container runtime, not a bare-metal Linux server.** Container behaviour, image
builds, the compose network, health checks and inter-service DNS are all genuinely Linux. Host-level
concerns (systemd, GPU passthrough on a physical host, firewall, SELinux) are **NOT VERIFIED**. That
distinction is material and I will not blur it.

## Clean-environment preparation — executed

```
docker compose --profile app down -v --remove-orphans
docker volume rm skills4future_db_data skills4future_ollama_models
docker rmi pgvector/pgvector:pg16 pgvector/pgvector:pg17 redis:7-alpine

containers left: 0   volumes left: 0
```

All project images were then rebuilt/pulled from scratch:

```
skills4future-client:latest  1.86 GB   (built)
skills4future-server:latest   688 MB   (built)
ollama/ollama:latest         8.04 GB   (pulled)
pgvector/pgvector:pg16        621 MB   (pulled)
redis:7-alpine               57.8 MB   (pulled)
```

## Deployment result — `docker compose --profile app up -d`

| # | Verification target | Result | Class |
|---|--------------------|:------:|-------|
| 1 | Docker Compose parses/resolves | ✅ exit 0 | Execution |
| 2 | Network creation | ✅ `skills4future_s4f_net` (bridge) | Execution |
| 3 | Volume creation | ✅ `db_data`, `ollama_models` | Execution |
| 4 | PostgreSQL | ✅ **healthy** | Execution |
| 5 | Redis cache | ✅ **healthy** | Execution |
| 6 | **Ollama** | ✅ **healthy** | Execution |
| 7 | **bge-m3 automatic availability** | ✅ **VERIFIED** | Execution |
| 8 | Server image builds + starts | ✅ builds, starts, then refuses (see 10) | Execution |
| 9 | Frontend startup | ❌ **FAILED** — host port conflict | Execution |
| 10 | Backend startup completes | ❌ **FAILED** — no generation credential | Execution |
| 11 | Health endpoints | ❌ **NOT REACHED** | — |
| 12 | Runtime validation / active KB | ❌ **NOT REACHED** — 0 tables | Execution |

### 7 — bge-m3 automatic availability: the headline pass

This was the outstanding unverified criterion from the previous cycle. It now has evidence:

```
ollama-init-1  | pulling daec91ffb5dd: 100% ▕████████████▏ 1.2 GB/1.2 GB  11 MB/s
ollama-init-1  | verifying sha256 digest
ollama-init-1  | writing manifest
ollama-init-1  | success
ollama-init-1  | bge-m3 ready
ollama-init-1  | Exited (0)

$ docker exec skills4future-ollama-1 ollama list
NAME             ID              SIZE      MODIFIED
bge-m3:latest    790764642607    1.2 GB    25 seconds ago
```

The health check gated correctly — `ollama` reported healthy only after the model was present, and
`server` waited on `service_healthy` before starting. **End users installed nothing.**

## Deployment defects found

### D-1 · No schema bootstrap — **BLOCKING**
```
SELECT count(*) FROM information_schema.tables WHERE table_schema='public';  →  0 tables
ERROR: relation "kb_versions" does not exist
```
Neither the compose file nor the server image runs `alembic upgrade head`. A clean volume yields an
empty database. Verified: `grep -E "alembic|migrate" server/Dockerfile docker-compose.yml` → no match.

### D-2 · No knowledge-base bootstrap — **BLOCKING**
`server/.knowledge-store` (the normalised blobstore the loader reads) is **git-ignored with 0 tracked
files**. `server/knowledge_sources` has 74 tracked files (10 PDFs + 64 docs/metadata), but no
committed artifact carries a publishable KB. A clean clone therefore cannot reconstitute the
knowledge base offline. The one committed dump (`.kb-backup-20260723-122851.sql`, 279 KB, 5 data
statements) is not a usable seed — and is itself repository hygiene debt.

### D-3 · Backend cannot start without an operator-supplied credential — **INHERENT, not fixable**
```
BootValidationError: generation provider 'grok' has no API credential configured
ERROR:    Application startup failed. Exiting.
```
`server/.env.example` contains **0 uncommitted credential lines** — correctly, because working
secrets must never be committed. Boot validation then does exactly what it was built to do and
refuses to start.

**Consequence for the certification rule:** "deployment succeeds with only `git clone` +
`docker compose up -d`" is **unachievable for this platform, by design**. Any system that calls a paid
generation API requires the operator to supply a key. This is not a defect to fix; it is a
prerequisite to document. Attempting to "fix" it by committing a credential would be a security
failure, not a deployment improvement.

### D-4 · Frontend host port is hard-bound — **MINOR**
```
Bind for 0.0.0.0:3000 failed: port is already allocated
```
Another container on this host already published `:3000`. The mapping is fixed in compose with no
override variable, so any host with something on 3000 fails the client. Fix: make the host port
configurable (`${CLIENT_PORT:-3000}:3000`).

## What actually works

Four of six services reached healthy on a completely clean environment, including the two that were
previously unverified (`ollama`, `ollama-init`). Both application images build from source. The
network, volumes, health-check gating and `depends_on` ordering all behaved correctly.

The failures are **bootstrap and configuration**, not container or image defects.

## Platform state restored

The teardown destroyed KB v4. It was restored from a pre-teardown `pg_dump` taken before any
destructive step:

```
restore errors: 0
tables=34
ACTIVE v4 | ollama:bge-m3@1024 | space=75f69d0ad7c0368c
1536-space=335  1024-space=131

answered conf=0.886 cites=6  <- What is Skills4Future?
answered conf=0.561 cites=6  <- સ્કિલ્સ4ફ્યુચર શું છે?
```

Serving from the **containerised** Ollama, in English and Gujarati.
