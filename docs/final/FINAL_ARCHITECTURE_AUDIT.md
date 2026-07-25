# Final Architecture Audit — v1.0.0

**Date:** 2026-07-25.

## Layering (enforced by `scripts/arch_check.py`) — PASSED (0 violations)
- No import cycles.
- **Thin API:** routers do not import AI/retrieval/prompt/vector/guardrail internals — they delegate to the orchestrator or a business service.
- **Layering:** `app.ai` never imports `app.api`/`app.business`; domain depends only on stdlib/ports.
- **Grounding invariant** present in `ai.contracts` (grounded-or-abstain).

### Fix applied during this audit
The Ask-PDF router (`routers/documents.py`) imported `app.ai.embeddings.service`, `app.ai.retrieval.filters`, and `app.ai.retrieval.vector_store` directly for its combined-mode KB snippet lookup — a **thin-API violation**. Resolved by extracting `kb_snippets(...)` into `app/business/kb_retrieval.py` (business may import AI internals; routers may import business). **Behaviour is unchanged** — the same read-only KB query — and the Ask-PDF suite (24 tests) still passes. This is a layering refactor, not an AI/business-logic change.

## Component map (one AI pipeline; channels are thin adapters)
```
Web UI · WhatsApp · LMS "/ask" ─▶ (thin adapters) ─▶ ORCHESTRATOR
                                     └ Hybrid RAG · Runtime Guard · Grounding · Citations · Provider Failover
Ask-PDF ─▶ DocumentIntelligence (session-isolated) ─▶ same generation router (failover + breakers)
Analytics ─▶ read-only over operational tables · System health ─▶ live probes
```
No duplicate chatbot exists: WhatsApp and LMS reuse `build_orchestrator(...).answer(...)`; Ask-PDF reuses the same generation router.

## No dead code / duplication
- 0 orphan routes (all registered routers exercised by tests).
- 0 `console.log`/`TODO`/`debugger` in application source.
- Provider abstraction (LLM + embedding + LMS) avoids duplicated integrations.
