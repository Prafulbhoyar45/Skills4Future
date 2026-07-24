# Deployment Validation — RC1 (Phase 2.9 §2)

Offline-verifiable items are marked ✅; environment-dependent items are DEFERRED with the exact
gate (executed in CI / staging rehearsal).

| Item | Status | Gate |
|------|--------|------|
| Backend build (image) | DEFERRED | `docker build server` (CI) |
| Frontend build | DEFERRED | `npm ci && npm run build` (CI) |
| Database migration | DEFERRED | `alembic upgrade head` on fresh Postgres (CI service) |
| Environment variables | ✅ | `.env.example` complete; typed fail-fast settings |
| Provider configuration | ✅ | config-driven (`S4F_AI_*`); adapters register |
| Object storage | ✅ | local provider (dev); object placeholder for prod |
| Health checks | ✅ | `/health`, `/health/ready` (503 when down), `/health/live` |
| OpenAPI generation | DEFERRED | build app → `openapi.json` (CI) |
| SSE | ✅ (contract) | streaming adapter + tests; live check in staging |
| Rollback validation | ✅ (procedure) | blue/green + `ROLLBACK-CHECKLIST.md`; rehearse in staging |

**Deployment rehearsal:** run the full `release-gate.yml` + a staging deploy + rollback drill before
Full GO. **Recommendation:** CONDITIONAL — config/health/rollback procedures ready; execute the
networked rehearsal.
