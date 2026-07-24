# Application Lifecycle Guide (LLD §5, HLD §7)

## Factory

`create_app(settings?)` is the composition root (`app/core/app_factory.py`). It:
1. Resolves validated `Settings` (fail-fast — LLD §9.1).
2. Builds the `FastAPI` app with OpenAPI 3.1 metadata, tags, servers, lifespan.
3. Configures the middleware stack (order below).
4. Registers exception handlers (AICD §12).
5. Mounts the versioned API router (`/api/v1`) + root liveness alias.
6. Declares OpenAPI security-scheme placeholders (not enforced).

## Startup (lifespan `__aenter__`)
- Validate settings (fail-fast).
- Configure structured JSON logging (LLD §10).
- Record `app_startup_total` metric; log `app.startup`.
- **No DB connection at startup** — readiness is probed on demand so the app can boot
  and report DOWN via `/health/ready` until the DB is available (SIDA §11).

## Shutdown (lifespan `__aexit__`)
- Dispose the SQLAlchemy engine pool (graceful — SIDA §11).
- Log `app.shutdown`. Never raises.

## Middleware order (edge → endpoint)
```
TrustedHost → CORS → GZip → SecurityHeaders → BodySizeLimit → RequestLogging → CorrelationId → endpoint
```
Correlation binding is innermost so ids are set closest to the handler; host/security
checks run first at the edge. (Starlette applies middleware in reverse registration
order — the factory adds them innermost-first to achieve this.)
