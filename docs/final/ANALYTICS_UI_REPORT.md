# Analytics Dashboard — UI Report

**Date:** 2026-07-25. Admin-only page at `/analytics`, built on the existing design system. Verified by headless client-side navigation (the real user flow).

## Layout
- `app/(admin)/analytics/page.tsx` → `ProtectedRoute requireRole="administrator"` + `AppShell` + `AnalyticsDashboard`.
- Sections rendered: **Overview · Language · Chat type · Providers · Knowledge Base · User activity · System health**, plus honest empty states for **Documents · Security · Performance**.
- Admin-only **Analytics** link added to the sidebar nav (client-side `Link`).

## Visualization (dependency-free, enterprise-plain)
- **Stat cards** (overview, KB, user activity) — show `—` when a metric is `null`.
- **SVG donut** for language distribution (verified: 12 segments across en/hi/gu/unknown).
- **CSS bar lists** for chat-type and provider usage.
- **Tables** for most-used sources and most-asked questions (with empty fallbacks).
- **Status pills** for system health (green ok / amber otherwise).
- **Range filter** tabs: Today / Last 7 days / Last 30 days / All time — re-fetch on change.

## States
- **Loading:** spinner + "Loading analytics…".
- **Error:** alert card with the failure reason.
- **Empty:** explicit "No data available yet." with a one-line reason (e.g. "Uploaded documents are processed in an ephemeral session workspace and are not persisted").
- **Dark / light:** via existing HSL tokens; glass cards (`bg-card/50 backdrop-blur`); responsive grid.

## Verified (headless, real login → click Analytics link)
| Check | Result |
|---|---|
| Analytics link visible **for admin** | ✅ |
| Navigates to `/analytics` (client-side) | ✅ |
| All 6 data sections present | ✅ |
| Real numbers (Conversations, Grounded) | ✅ |
| Donut chart rendered (12 segments) | ✅ |
| Range filter tabs (4) switch + refetch | ✅ |
| Honest "No data available yet" empty states | ✅ |
| Dark-mode toggle, no crash | ✅ |
| **Non-admin (trainer) → `/forbidden`** | ✅ blocked |
| Console errors / warnings | ✅ **0 / 0** |

## Note (pre-existing, not introduced here)
A hard browser reload of any protected route (`/admin`, `/analytics`) briefly races the auth hydration and can bounce to `/login` — this is an **existing ProtectedRoute behaviour** (verified identical on `/admin`), not specific to analytics. In-app (client-side) navigation — the normal flow — works, as shown above.
