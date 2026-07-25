# Analytics Dashboard — Architecture

**Date:** 2026-07-25 · **Additive-only.** No chat logic, RAG, Runtime Guard, citations, provider failover, Ask-PDF, voice, or conversation flow was modified. The dashboard **reads existing stored data**; it never writes to the chat path and never fabricates numbers.

## Data sources (real, already-stored)
| Table (rows at build) | Feeds |
|---|---|
| `chat_sessions` (375) | conversations, users, language, DAU/WAU, avg chats/user |
| `messages` (406) | messages, outcome (answered/abstained/refused), today's counts, avg length |
| `citations` (459) | grounded count, avg citation count, most-used sources (→ `chunks`→`documents` titles) |
| `audit_logs` → `chat.interaction` payload (381) | provider/model usage, most-asked questions |
| `users` (3) | total users |
| live probes | system health (DB, vector store, KB version, Ollama embeddings, LLM breaker) |

## Honest empty states ("No data available yet")
These have **no stored source**, so the UI shows an explicit empty state — nothing invented:
- **Documents** — uploads live in an in-process session workspace, not persisted.
- **Provider failures / failovers / latency** — `provider_usage` table is empty (not written by the chat path).
- **Performance / response-time** — no per-request latency stored.
- **Security counters** — Runtime-Guard/injection events are logged operationally but not persisted as queryable rows.
- **Feedback** — `feedback` table empty.

## Components
```
Admin UI  (app/(admin)/analytics/page.tsx, ProtectedRoute requireRole=administrator)
   └─ features/analytics/AnalyticsDashboard.tsx   ← stat cards, donut, bar lists, tables, health pills, range filter
        └─ services/analytics.ts  → GET /api/v1/analytics/dashboard?range=… , /analytics/health
              └─ routers/analytics.py  (require_roles(ADMINISTRATOR))
                    └─ business/analytics.py  AnalyticsService  → raw SQL over the tables above
```

## Security model
- **Server is the authority:** both endpoints require the `ADMINISTRATOR` role (`require_roles`). Students/trainers get **403**.
- **UI gate:** `ProtectedRoute requireRole="administrator"` (same pattern as the existing `/admin` page); non-admins are routed to `/forbidden`. An admin-only Analytics link was added to the sidebar (client-side `Link`).

## Charts (no new dependency)
Lightweight, dependency-free, enterprise-plain (no flashy animation): SVG donut (language), CSS bar lists (chat-type, provider), stat cards (overview, KB, user activity), tables (top sources / top questions), status pills (health). Dark/light via the existing token system; responsive grid.

## Filters
`Today · Last 7 days · Last 30 days · All time` — mapped server-side to **fixed, safe** `created_at` predicates (user input never interpolated into SQL).
