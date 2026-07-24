# Backend Guide (Phase 2.3)

The backend is a **FastAPI** application assembled by an application factory, following
the frozen LLD §5 layering. Phase 2.3 delivers the **framework only** — no business
logic, auth, chat, AI, or feature routes.

## Layering (LLD §5)

```
API layer (routers, DTOs, DI)  →  Business (use-cases)*  →  Domain (ports)*  ←  Infrastructure (adapters)
                                                                                   ↑
                                          Cross-cutting: middleware · exceptions · config · logging · observability
* not implemented in Phase 2.3
```

## Module map (added/used this phase)

| Path | Purpose |
|------|---------|
| `app/core/app_factory.py` | `create_app()` composition root |
| `app/core/lifespan.py` | startup/shutdown lifecycle |
| `app/main.py` | ASGI entrypoint (`app.main:app`) |
| `app/api/router.py` | `/api/v1` router registry + extension point |
| `app/api/routes/{health,meta}.py` | framework routes only |
| `app/api/deps/providers.py` | DI: settings, session, UoW, repo factory, logger |
| `app/api/dto/common.py` | health/version response schemas |
| `app/middleware/*` | correlation, request logging, security headers, body limit |
| `app/exceptions/handlers.py` | handlers → AICD §12 `ErrorEnvelope` |
| `app/health/*` | readiness aggregation |
| `app/security/*` | rate-limit/CSRF placeholders |
| `app/events/*` | domain/integration event base + dispatcher |
| `app/observability/*` | metrics registry + tracing hooks |
| `workers/*` | worker foundation (no concrete workers) |

## Run it

```bash
make setup && docker compose up -d db
cd server && uvicorn app.main:app --reload   # http://localhost:8000
#   /docs  /redoc  /openapi.json
#   /api/v1/health  /api/v1/health/ready  /api/v1/version  /health/live
```

## Guides
- [Application Lifecycle](application-lifecycle.md)
- [Dependency Injection](dependency-injection.md)
- [Middleware](middleware.md)
- [Configuration](configuration.md)
- [Observability](observability.md)
- [Health Endpoints](health-endpoints.md)

## Rules
- Feature modules plug in via `register_feature_router()` — never edit the factory.
- All errors flow through the canonical envelope (AICD §12); abstention is never an error.
- No secrets in code/logs; correlation id on every request (AICD §3).
