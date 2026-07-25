# Final Regression Report — v1.0.0

**Date:** 2026-07-25. Release phase = additive/cleanup only. The only code changes: the authorized embedding-dimension test updates (1536→1024) and a **behaviour-preserving layering refactor** (extracted `kb_snippets` out of the Ask-PDF router into `app/business/kb_retrieval.py`). No AI/business logic, no schema, no API contract changed.

## Gates
| Gate | Result |
|---|---|
| Backend `pytest tests` (excl. host-only `verification/`) | ✅ **306 passed, 14 skipped, 0 failed** |
| Architecture fitness (`arch_check.py`) | ✅ **0 violations** (thin-API violation fixed) |
| `tsc --noEmit` | ✅ clean |
| ESLint | ✅ 0 problems |
| `vitest` | ✅ 15/15 |
| `next build` | ✅ 13 routes, 103 kB shared |
| Console errors/warnings (headless) | ✅ 0 / 0 |

## Capability matrix — all unchanged
| Capability | Evidence |
|---|---|
| Hybrid RAG | graph + hybrid tests pass; grounded cited answers | ✅ |
| Runtime Guard | injection refused via web + WhatsApp + `/lms/ask` | ✅ |
| Citation Engine | citations rendered + persisted | ✅ |
| Provider Failover | failover + breaker tests pass | ✅ |
| Voice | fallback + unit tests | ✅ |
| Analytics | dashboard real data + channels + LMS | ✅ |
| Ask PDF | 24 engine+API tests pass (post-refactor) | ✅ |
| WhatsApp | 12 channel tests pass | ✅ |
| LMS | 7 tests pass | ✅ |
| Starter Cards | 12 grounded, headless verified | ✅ |

**Zero regressions.**
