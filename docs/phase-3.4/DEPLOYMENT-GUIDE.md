# Deployment Guide — Production AI Platform v1.0 (Phase 3.4)

Provisioning and deployment of the Skills4Future platform. Covers Steps 1–2. Pipeline execution is in
[PRODUCTION-RUNBOOK.md](PRODUCTION-RUNBOOK.md); day-2 ops in [OPERATIONS-MANUAL.md](OPERATIONS-MANUAL.md).

> **Environment note.** These are provisioning *specifications*, validated against the codebase's
> config contracts. This authoring environment has no cloud access, DB stack, or provider keys, so
> nothing below is claimed as "provisioned" — execute in the target environment.

## 1. Topology

```
            ┌─────────────┐     ┌──────────────────┐
 Internet ─▶│  Ingress/LB │────▶│  Frontend (Next) │  (zero-AI; calls API only)
   (TLS)    │  (TLS term) │     └──────────────────┘
            │  WAF, HSTS  │────▶┌──────────────────┐    ┌──────────────────────┐
            └─────────────┘     │  API (FastAPI)   │───▶│ PostgreSQL 16+pgvector│ (primary + replica)
                                │  thin, RBAC/JWT  │    └──────────────────────┘
                                │  AI Runtime      │───▶┌─────────┐  ┌──────────────┐
                                └──────────────────┘    │  Redis  │  │ Object storage│
                                        │               └─────────┘  └──────────────┘
                                        ▼
                             Embedding + LLM providers (abstracted; Gemini/OpenAI/Claude/Ollama)
   Ingestion CLI (crawl→publish) runs as a Job/CronJob, same image, same DB.
```

## 2. Step 1 — Provision infrastructure

| Component | Spec | Notes |
|-----------|------|-------|
| **PostgreSQL** | Managed PG 16, HA primary + read replica, PITR on | app role least-privilege (no DDL at runtime; migrations run as a separate role) |
| **pgvector** | extension `vector` enabled; HNSW cosine index (created by Alembic) | `S4F_DB_EMBEDDING_DIMENSION` must equal model output dim (OI-8) |
| **Redis** | Managed, TLS (`rediss://`), eviction `noeviction` for rate-limit correctness | `S4F_REDIS_URL` → vault |
| **Object storage** | S3/GCS bucket, versioning + SSE on, lifecycle for backups | workload-identity creds, no static keys |
| **Embedding/LLM provider** | Gemini/OpenAI/Claude (prod) or Ollama (self-host) | keys → vault; confirm embedding dim = 1536 (or update OI-8) |
| **Secrets** | Managed vault (SIDA §5) | only `*.example` in git; runtime injection |
| **TLS** | Managed cert at ingress; HSTS on; app behind proxy | `S4F_SECURITY_BEHIND_PROXY=true` |
| **Backups** | PG PITR (≤5 min RPO target), nightly logical dump, object-store versioning | see [BACKUP-RESTORE-GUIDE](BACKUP-RESTORE-GUIDE.md) |
| **Env vars** | from [deploy/.env.production.example](../../deploy/.env.production.example) | secrets marked ‹VAULT› |

## 3. Step 2 — Install & verify dependencies

```bash
pip install -e "server[all]"
python - <<'PY'
import importlib
for m in ["sqlalchemy","psycopg","pgvector","alembic","pydantic_settings"]:
    importlib.import_module(m); print("OK", m)
PY
cd server && alembic upgrade head        # creates schema incl. pgvector HNSW index
python -m app.ingestion.cli --help       # confirm CLI surface
```

Provider SDKs are loaded lazily by the provider registry per `S4F_AI_*_PROVIDER`; verify the selected
provider's SDK imports and a test embedding/completion succeeds (see runbook smoke test).

## 4. Deploy the application

1. Build one image (API + AI runtime + ingestion CLI share it).
2. Roll out API as a Deployment behind the ingress; readiness probe → `/health` (see Monitoring Guide).
3. Deploy the frontend (static/Next server) with `NEXT_PUBLIC_*` pointing at the API domain.
4. Register the ingestion CronJob (see [KNOWLEDGE-OPERATIONS-GUIDE](KNOWLEDGE-OPERATIONS-GUIDE.md)).
5. Run migrations as a pre-deploy Job with the migration role.

## 5. Validate before serving traffic
Run the [GO-LIVE-CHECKLIST](GO-LIVE-CHECKLIST.md). Do not route production traffic until KB v1.0 is
published (`is_active`) and the quality gate passes.
