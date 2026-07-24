# Health Endpoints Guide (AICD §4.9, SIDA §11)

| Endpoint | Purpose | Checks | Status codes |
|----------|---------|--------|--------------|
| `GET /api/v1/health` | Overall health summary | configuration + database | 200 (always; body carries status) |
| `GET /api/v1/health/live` | Liveness (process up) | none | 200 |
| `GET /health/live` | Root liveness alias (orchestrator probe) | none | 200 |
| `GET /api/v1/health/ready` | Readiness (gate traffic) | configuration + database | 200 up/degraded, **503 down** |

## Semantics
- **Liveness** = the process can serve requests → restart if failing.
- **Readiness** = dependencies are healthy → gate/route traffic. Returns **503** when
  DOWN so load balancers/orchestrators stop sending traffic (SIDA §11).
- **pgvector** presence is verified in the DB check (EDD §5) — missing → `degraded`.
- **No AI health** here (AI phase, AIEO §12).

## Response shape (AICD §11)
```json
{ "status": "up", "components": [ { "name": "database", "status": "up", "detail": null } ] }
```
