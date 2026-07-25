# Backend Release Report — 2026-07-25

Executed verification of the FastAPI + async SQLAlchemy + pgvector + LangGraph backend. No backend code
was changed in this audit (the only repo edits were a test-only demo seed, a compose restart policy, and
one stale e2e assertion).

## Test suite (executed in container)
`pytest tests --ignore=tests/verification` → **306 passed, 14 skipped, 1 warning** in 38.9s.
Coverage **73.88%** (gate 70%). Skips = DB-integration tests requiring a dedicated test Postgres
(`S4F_RUN_DB_TESTS`); those flows are covered live by the API testing below.

## Live API behaviour (executed)
| Endpoint | Evidence |
|---|---|
| `POST /auth/login` | 200 + JWT (sub/roles/exp); bad creds → 401 |
| `POST /chat` | grounded+cited answers; guard refusals; hybrid general-AI; multilingual |
| `POST /chat/stream` | SSE well-formed; invalid token → 401 (Playwright) |
| `GET /conversations` | own data 200; no token → 401 |
| `POST /document-workspace/upload` | ready, chunked; empty → 400; unsupported → 415 |
| `POST /document-workspace/chat` | grounded to uploaded doc with citation |
| `DELETE /document-workspace/{id}` | 204; list reflects removal |
| `GET /analytics/dashboard` | admin 200 real data; trainer → 403 |
| `GET /analytics/health` | db/vector/kb/embedding/llm all reported |
| `GET /lms/*` | 200, empty (Null provider); write → 405 |
| `GET/POST /whatsapp/webhook` | verify-token 403 on wrong; unsigned POST 403 (HMAC) |

## Provider health (from `/analytics/health`)
LLM provider = grok, chat model `llama-3.1-8b-instant`. Circuit breakers:
- `grok:llama-3.1-8b-instant` → **closed** (63 successes / 20 failures) — primary healthy.
- `grok:llama-3.3-70b-versatile` → half_open (quota-degraded).
- `grok:openai/gpt-oss-120b` → half_open (quota-degraded).

The failover chain + breaker are functioning: the primary model is healthy; degraded targets are isolated.
This is the mechanism that keeps the system **abstaining rather than fabricating** under quota pressure.

## Data layer
DB healthy (pgvector), 466 vectors, KB active version 4, migrations applied (server depends on
`migrate` completing). Embeddings self-hosted (Ollama bge-m3, dim 1024) — no external embedding quota.

## Verdict
Backend verified by executed evidence: 306 tests green, all critical endpoints behaving to contract,
failover/breaker healthy, data layer sound. **No backend defect outstanding.**
