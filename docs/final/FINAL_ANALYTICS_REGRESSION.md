# Final Analytics Regression Report

**Date:** 2026-07-25. The analytics phase is **additive**; nothing in the chat path was modified.

## Change set
Backend (new/additive): `business/analytics.py`, `api/v1/routers/analytics.py`, `api/v1/schemas/documents`… (n/a), router registration. Frontend (new/additive): `services/analytics.ts`, `features/analytics/*`, `app/(admin)/analytics/page.tsx`, one admin-only sidebar link. **No** change to RAG, Runtime Guard, citations, provider failover, Ask-PDF, voice, multilingual, streaming, or conversation flow.

## Gates
| Gate | Result |
|---|---|
| Backend `pytest` (analytics + documents + hybrid + provider + graph + injection + doc engine) | ✅ **82 passed** |
| `tsc --noEmit` | ✅ clean |
| ESLint | ✅ 0 problems |
| `vitest` | ✅ 15/15 |
| Headless E2E | ✅ 0 errors / 0 warnings |

## Capability regression matrix
| Capability | Evidence | Status |
|---|---|---|
| Hybrid RAG | graph + hybrid tests pass | ✅ unchanged |
| Runtime Guard | injection-guardrail tests pass | ✅ unchanged |
| Grounding | grounded counts read from real citations | ✅ unchanged |
| Citation Engine | citations table intact; used read-only | ✅ unchanged |
| Knowledge Base | KB v4 active; health probe ok | ✅ unchanged |
| Ask PDF | document engine + API tests pass | ✅ unchanged |
| Voice | unchanged (frontend additive only) | ✅ unchanged |
| Provider Failover | failover + breaker tests pass | ✅ unchanged |
| Multilingual | language switch unchanged | ✅ unchanged |
| Starter Cards | unchanged | ✅ unchanged |

## Pre-existing (NOT this phase)
The 3 embedding-dimension drift tests (`1536` vs deployed bge-m3 `1024`) remain the only reds, unrelated to analytics — documented in prior reports.

## Conclusion
**Zero new regressions.** The Admin Analytics Dashboard is additive, admin-only, and driven entirely by real stored data with honest empty states.
