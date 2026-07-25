# LMS Integration — Architecture (Phase 8)

**Date:** 2026-07-25 · **Additive only.** No change to Hybrid RAG, Runtime Guard, Citation Engine, Provider Failover, Voice, Analytics, WhatsApp, Ask-PDF, existing chat APIs, or auth.

## It integrates with an LMS — it is NOT an LMS
There is no Moodle/Canvas/Classroom clone here. A **provider abstraction** normalizes any real LMS into shared read-only contracts; the assistant reads course/assignment/announcement/resource/calendar/grade/progress data and answers questions about it using the **one existing AI pipeline**.

```
Student ─▶ My Learning (web) ─▶ LMS API ─▶ LMSService (role-scoped)
                                              └─▶ LMSProvider  ── Null (default) | real connector
AI question ─▶ /lms/ask ─▶ (LMS text as context) ─▶ ORCHESTRATOR  (Hybrid RAG · Runtime Guard ·
                                                     grounding · citations · provider failover)
```

## Components (all new, additive)
| Module | Role |
|---|---|
| `lms/contracts.py` | `Course, Assignment, Announcement, Resource, CalendarEvent, Grade, ProgressSummary` (read-only projections) |
| `lms/provider.py` | `LMSProvider` Protocol + **`NullLMSProvider` (default → empty, no fabrication)** + `InMemoryLMSProvider` (tests/dev). `build_lms_provider(name)` selects via `S4F_LMS_PROVIDER` |
| `lms/service.py` | role-scoped access keyed by the **authenticated user id only** + unified search + `ai_context` |
| `routers/lms.py` | 10 read endpoints + `/lms/ask` (reuses the orchestrator) |
| `business/analytics.py` (+) | LMS provider status + engagement (empty until connected) |
| `features/lms/MyLearning.tsx` (+) | student "My Learning" view with honest empty states |

## One AI pipeline (no second chatbot)
`/lms/ask` fetches the relevant LMS text (course/assignment) — when present — and passes it as *context* into the **same** `build_orchestrator(...).answer(...)`. With no LMS connected, there is no context and the Knowledge Base answers the question. Grounding, Runtime Guard, citations and failover are unchanged and apply identically.

## Honest default (no live LMS)
The default provider is `null`: every list is empty, so the UI shows **"No learning data available."** Courses, assignments, grades and progress are **never fabricated**. Connecting a real LMS is a config change + a connector class — additive, no caller edits.
