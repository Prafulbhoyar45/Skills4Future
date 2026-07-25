# Analytics — Validation Report

**Date:** 2026-07-25. Every item below was executed.

## Backend (`pytest tests/api/test_analytics_api.py` — 3/3 pass)
- Role-based access: unauth → 401/403; **trainer → 403**; admin → 200.
- Real data present (conversations/messages/users/language/chat-type/KB/provider) with concrete non-fabricated values.
- Honest empty states: `avg_response_time_ms`, `documents`, `security`, `performance`, `chat_type.ask_pdf` = `null`.
- Filters: today/7d/30d/all → 200; invalid → 422.
- Health: backend/DB/vector store/KB/embedding = `ok` via live probes.

## Frontend gates
- `tsc --noEmit`: **clean**.
- ESLint: **0 problems**.
- `vitest`: **15/15** (8 files).

## Headless UI (real admin login → client-side nav)
- Admin sees Analytics link; navigates to `/analytics`; all sections render with real numbers; donut (12 segments), 4 range tabs, empty states, dark mode — **0 console errors, 0 warnings**.
- Trainer → `/forbidden` (blocked).

## Database queries (verified against real rows)
Counts cross-checked directly against the tables: chat_sessions=375/380, messages=406/416, citations=459, audit `chat.interaction`=381 (provider grok=140/gemini=18), users=3. Language and outcome breakdowns match the grouped SQL.

## Success criteria
| Criterion | Status |
|---|---|
| Dashboard available only to Admins | ✅ (403 API + `/forbidden` UI) |
| Every metric from real application data | ✅ |
| No fabricated analytics | ✅ (null → empty state) |
| Charts update correctly | ✅ (filter re-fetch verified) |
| Filters work | ✅ |
| APIs secured | ✅ |
| Zero console errors | ✅ |
| Zero regressions | ✅ (see FINAL_ANALYTICS_REGRESSION) |
| Honest empty state where no data | ✅ |
