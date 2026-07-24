# Architecture Compliance Report — Phase 3.4

**Date:** 2026-07-22 · **Verification:** `python scripts/arch_check.py` → **PASSED** · full server `compileall` → OK

Confirms the production deployment introduced **no architecture, schema, retriever, LangGraph,
frontend, API, embedding, connector, or business-logic changes**, and that all invariants hold.

## 1. Automated fitness check (executed)
`scripts/arch_check.py` (AST-based) passed: **no import cycles**, **thin-API** (no business logic in
routes), **layering** respected, **all `app.*` imports resolve**, **grounded-or-abstain invariant**
present, **frontend contains zero AI**. Full `app/` tree compiles.

## 2. Invariants — status
| Invariant | Status | Evidence |
|-----------|--------|----------|
| Grounded-or-abstain (+ provenance) | ✅ | arch_check grounding rule; retriever/orchestrator unchanged |
| Immutable knowledge versions | ✅ | publish flips only `is_active`; Phase 3.3 verified determinism |
| Provider abstraction | ✅ | provider registry; `S4F_AI_*_PROVIDER` swappable; no provider hardcoding |
| Metadata-first retrieval | ✅ | metadata pre-filter before ANN (unchanged) |
| Role-scoped retrieval | ✅ | `role_scopes` on documents; RBAC validation in Security Guide |
| Thin API | ✅ | arch_check thin-API rule |
| Frontend zero-AI | ✅ | arch_check frontend-no-AI rule |
| Connector abstraction | ✅ | website connector behind Connector ABC; unchanged interface |
| Knowledge lifecycle | ✅ | crawl→register→approve→embed→index→verify→publish via existing services |

## 3. Change ledger for Phase 3.3–3.4
| Change | Type | Justification |
|--------|------|---------------|
| `connectors/website/parser.py` — whole-token boilerplate matching + HTML void-tag skip fix (**S4F-EXTRACT-01**) | **Bug hotfix** (Phase 3.1), user-authorized | Existing extractor yielded 0 documents on the real site; matching-semantics fix only, keyword set unchanged, clean-markup regression passes, arch_check green |
| `deploy/.env.production.example`, `docs/phase-3.4/*`, `docs/phase-3.3/*` | Deployment/ops artifacts | Non-code; no runtime behavior change |
| `.gitignore` (`.ingestion-store`, `.p32store`) | Hygiene | Prevent committing local stores |

No schema/retriever/LangGraph/API/frontend/embedding/business-logic files were modified. The single
code change is a scoped defect fix explicitly authorized to make the real crawl functional.

## 4. Verdict
**COMPLIANT.** Architecture frozen and green; the only code delta is an authorized Phase 3.1 bug
hotfix, fully documented and invariant-preserving.
