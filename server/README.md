# server/ — Backend (FastAPI) + AI Layer + Workers

Independent deployment unit (HLD; SIDA §8). Organized as a **modular monolith** with
strict inward dependency (Clean/Hexagonal — LLD §4, §17):

```
API Layer → Business Layer → Domain (ports) ← Infrastructure (adapters)
                                   ↑
                              AI Layer (LangGraph)
```

## Layout (LLD §2.3–2.4)

| Path | Layer | Phase implemented |
|------|-------|-------------------|
| `app/api/` | Routers, DTOs, validation, SSE | Backend/API |
| `app/business/` | Use-cases, RBAC policies | Backend |
| `app/domain/` | Entities, **ports**, error hierarchy | Backend/Domain |
| `app/ai/` | LangGraph nodes, providers, RAG, validation | AI Layer |
| `app/infrastructure/` | Adapters: llm, persistence, cache, storage, queue, identity | Backend/DB |
| `app/middleware/` | correlation-id, auth, rate-limit, exception, logging | Backend |
| `app/config/` | **Typed settings loader** ✅ Phase 2.1 | — |
| `app/logging/` | **Structured logging (9 channels)** ✅ Phase 2.1 | — |
| `app/exceptions/` | **Exception hierarchy + error envelope** ✅ Phase 2.1 | — |
| `app/observability/` | metrics/tracing instrumentation | Backend/Infra |
| `app/utils/` | pure cross-cutting helpers | as needed |
| `workers/` | async ingestion/embedding/eval | AI/DB |
| `migrations/` | DB migrations (no SQL in Phase 2.1) | DB |

> ✅ = implemented in Phase 2.1. Everything else is a directory marker with
> `.gitkeep`, to be implemented in its owning phase. **Do not implement out of phase.**

## What Phase 2.1 delivers here

- `app/config/` — typed, validated, fail-fast settings + feature-flag foundation.
- `app/logging/` — JSON logging, nine channels, correlation/trace context, PII redaction.
- `app/exceptions/` — full error category hierarchy + canonical error envelope (AICD §12).
- `tests/` — foundation smoke tests so CI is green.

No FastAPI app, endpoints, database, or AI code yet — by design.

## Local commands

```bash
# from repo root
make setup            # creates .venv and installs server[dev]
make server-check     # ruff + mypy + pytest for the server
```

Or directly:

```bash
python -m venv .venv && . .venv/Scripts/activate     # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy app && pytest
```

## Standards

Strict typing (`mypy --strict`), Ruff (lint+format+imports+security), 100-char lines,
`snake_case` modules (LLD §16). Dependencies pinned to exact versions (SIDA §7).
