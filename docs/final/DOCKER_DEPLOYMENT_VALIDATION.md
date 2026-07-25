# Docker Deployment Validation

**Date:** 2026-07-24 · Honest classification of what was and was not executed.

## What was verified

| Check | Result | Class |
|-------|--------|-------|
| Compose file parses and resolves | `docker compose config --quiet` → exit 0 | **Execution** |
| `ollama` service defined | listed by `docker compose config --services` | **Execution** |
| `ollama-init` service defined | listed | **Execution** |
| Health check + `depends_on: service_healthy` wiring | present in the resolved config | **Execution** |
| Named volume for model persistence | `ollama_models` declared | **Execution** |
| Contract v2 env wired to the backend service | `S4F_AI_EMBEDDING_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://ollama:11434`, `S4F_DB_EMBEDDING_DIMENSION=1024` | **Inspection** |
| Ollama serving bge-m3 | `/api/tags` 200; embeddings returned at 1024 dims | **Execution** (host install) |
| Application against a live Ollama | 12/13 questions answered with citations | **Execution** |

```
$ docker compose config --quiet   → VALID
$ docker compose config --services
  cache
  db
  ollama
  ollama-init
```

## What was NOT executed — stated plainly

**`docker compose --profile app up -d` was not run end to end in this environment.**

| Not verified | Why |
|--------------|-----|
| `ollama` container starts and passes its health check | Validation ran against a **host-installed** Ollama at `localhost:11434`, not the container |
| `ollama-init` pulls bge-m3 on a clean host | Model was already present on the host |
| Backend container waits for `service_healthy` | Backend ran from source, not the container |
| First-boot timing on a clean Linux server | Not measured |
| `client` and `server` images build | The `app` profile has never been exercised in this repository state |

Classification: **NOT VERIFIED** for the containerised path. The compose definition is
syntactically valid and its wiring is correct by inspection, but "works on any Linux server via
`docker compose up -d`" has **not been demonstrated** and I will not claim it.

## Why the distinction matters

Every embedding result in this migration — KB v4's 131 vectors, the 13 end-to-end queries, the
concurrency sweep — came from a **real bge-m3 instance over HTTP**, using the same adapter, the same
`/api/embed` endpoint and the same payload the container would serve. The *application* side of the
integration is proven.

What is unproven is the *packaging*: whether the container starts, whether the health check gates
correctly on a cold host, and how long the first pull takes. Those are real risks and none of them
were tested here.

## To close this gap

```bash
docker compose --profile app up -d
docker compose ps                                  # ollama must reach "healthy"
docker compose logs ollama-init                    # expect "bge-m3 ready"
curl -s localhost:8000/health/ready | jq .status   # expect "up"
```

Then re-run PAT-2 against the containerised stack.

## Risk assessment

| Risk | Likelihood | Impact | Note |
|------|:----------:|:------:|------|
| First pull exceeds the health-check retry budget | Low | Medium | 60 retries × 10 s = 10 min, plus a 30 s start period, for a ~1.2 GB model |
| GPU not exposed to the container | Medium | High | The measured figures are GPU-backed; CPU-only will be materially slower. The compose file does **not** request GPU resources — a deliberate omission, since GPU syntax is host-specific and a wrong reservation prevents startup entirely |
| Host port 11434 already in use | Low | Low | Remove the host port mapping; the backend uses the service name |
