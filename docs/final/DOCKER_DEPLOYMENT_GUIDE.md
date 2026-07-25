# Docker Deployment Guide — v1.0.0

## Services (docker-compose.yml)
| Service | Image/build | Health | Restart |
|---|---|---|---|
| `db` | pgvector/pgvector:pg16 | `pg_isready` | policy per profile |
| `redis` | redis | `redis-cli ping` | — |
| `ollama` | ollama/ollama | `ollama list \| grep bge-m3` | — |
| `migrate` | server image | one-shot (Alembic) — gates `server` via `service_completed_successfully` | `no` |
| `server` | server image (multi-stage; `target: development`/production) | Dockerfile `HEALTHCHECK` → `/api/v1/health/ready` | `unless-stopped` |

Profiles: `app` (runtime), `bootstrap` (seed KB), `backup` (pg_dump). Self-hosted **bge-m3** is pulled into the Ollama service — end users never install anything.

## Bring up
```
cp server/.env.example server/.env          # then set real secrets via your vault/CI, NOT the file
docker compose build
docker compose up -d db redis ollama
docker compose run --rm migrate              # Alembic migrations (idempotent)
docker compose up -d server
curl -fsS localhost:8000/api/v1/health/ready # expect 200
```
Frontend (client) is built separately (`next build` → `next start`, or a static/CDN host).

## Health
- **Liveness:** `GET /api/v1/health/live` (process up).
- **Readiness:** `GET /api/v1/health/ready` (dependencies ready) — used by the container HEALTHCHECK.
- **Deep health (admin):** `GET /api/v1/analytics/health` (DB, vector store, KB version, embedding provider, LLM breaker).

## Graceful shutdown
Uvicorn handles SIGTERM (finishes in-flight requests); `docker compose down` stops in dependency order. `restart: unless-stopped` on `server` auto-recovers crashes but not intentional stops.

## Notes
- The runtime image bakes application code (no source mount) — deploys are immutable; a code change requires `docker compose build` + `up -d --force-recreate server`.
- Do **not** run `next build` into a directory a `next dev` is serving (mixed `.next` corrupts chunk serving).
