# API Guide (Phase 2.6)

The Enterprise API Layer (`server/app/api/v1/`) — the **transport layer** over the existing
services (knowledge — Phase 2.4) and AI runtime (`AIOrchestrator` — Phase 2.5). Routers are
**thin**: they authenticate → authorize → validate → delegate → shape a response. No AI,
retrieval, prompt building, pgvector access, or business rules live in routers.

## Request flow (mandated)
```
Authentication → Authorization → Validation → AIOrchestrator → Persistence → Response
```

## Packages (`app/api/v1/`)
| Package | Purpose |
|---------|---------|
| `security/` | Principal, JWT + API-key validators, scopes |
| `dependencies/` | auth, authz (RBAC), services (orchestrator/use-case DI), pagination |
| `schemas/` | Pydantic v2 DTOs (chat/conversations/knowledge/admin) — errors reuse ErrorEnvelope |
| `routers/` | chat, conversations, knowledge, admin (thin) |
| `streaming/` | SSE events + adapter (consumes AIOrchestrator output) |
| `middleware/` | rate limiting |

## Endpoints (AICD §4)
- **Chat:** `POST /api/v1/chat`, `POST /api/v1/chat/stream` (SSE), `POST /api/v1/chat/feedback`
- **Conversations:** `GET /api/v1/conversations`, `GET /api/v1/conversations/{id}/messages`
- **Knowledge:** `POST /documents/init|/documents`, `GET /documents/{id}` `/versions`,
  `POST /document-versions/{id}/transition`, `GET|POST /kb-versions`
- **Admin:** `GET /admin/config|providers|evaluation|metrics|feature-flags`
- **Framework:** `GET /api/v1/health`, `/health/ready`, `/api/v1/version` (Phase 2.3)

## Guides
[Authentication](authentication-guide.md) · [Authorization](authorization-guide.md) ·
[REST](rest-guide.md) · [Streaming](streaming-guide.md) · [Errors](error-guide.md) ·
[Integration](integration-guide.md)
