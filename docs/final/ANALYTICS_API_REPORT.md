# Analytics API — Report

**Date:** 2026-07-25. Two read-only, admin-only endpoints. Every figure derives from real stored data; unstored metrics return `null` (honest empty).

## Endpoints (prefix `/api/v1/analytics`)
| Method | Path | Auth | Returns |
|---|---|---|---|
| GET | `/dashboard?range=today\|7d\|30d\|all` | `ADMINISTRATOR` | 10-section dashboard from real data |
| GET | `/health` | `ADMINISTRATOR` | live system health (backend/DB/vector store/KB/embedding/LLM) |

Invalid `range` → **422** (validated). Files: `app/api/v1/routers/analytics.py`, `app/business/analytics.py`, `app/api/v1/schemas`… (thin), registered in `routers/__init__.py`.

## Sections & source
- **Overview** — conversations/messages/users, today's counts, avg conversation length *(real)*; avg response time `null` *(no latency stored)*.
- **Language** — counts + daily trend from `chat_sessions.language` *(real)*.
- **Chat type** — Knowledge Base (answered+cited), General AI (answered, no cite), Abstained, Refused from `messages`+`citations` *(real)*; Ask-PDF/Combined `null` *(ephemeral)*.
- **Providers** — requests by provider/model from the `chat.interaction` audit payload *(real)*; failures/failovers/latency `null` *(not stored)*.
- **Knowledge Base** — avg citation count, grounded/general/abstained/rejected, top sources (document titles), most-asked questions *(real)*.
- **User activity** — DAU/WAU, avg chats/messages per user *(real)*.
- **Documents / Security / Performance** — `null` *(no stored source → empty state)*.
- **Health** — live probes (DB `SELECT 1`, `embeddings` count, active `kb_versions`, Ollama `/api/tags`, provider circuit-breaker snapshot). No generation call (no quota cost).

## Evidence (executed — `tests/api/test_analytics_api.py`, 3/3 pass)
- **Role enforcement:** unauthenticated → 401/403; **trainer → 403** on `/dashboard` and `/health`; admin → 200.
- **Real data (admin, range=all):** conversations=380, messages=416, users=3, avg length=2.0; languages en=128/hi=35/gu=26/unknown=191; chat-type KB=81/abstained=120/refused=7; avg citations=5.89; providers grok=140/gemini=18.
- **Honest empties:** `avg_response_time_ms`, `documents`, `security`, `performance`, `chat_type.ask_pdf` all `null`.
- **Health:** backend/database/vector_store/knowledge_base/embedding_provider all `ok`.
- **Filters:** today/7d/30d/all → 200; `range=bogus` → 422.
