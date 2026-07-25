# Regression Report — Voice Verification + Starter Cards

**Date:** 2026-07-25. Confirms the starter-card restoration and voice verification introduced **no** change to any verified capability.

## Scope of change (frontend only)
`features/chat/features.ts` (+`STARTER_CARDS`), `features/chat/WelcomeScreen.tsx` (hub/quickstart mode + `QuickStartCard`). No new voice code this task (voice was shipped previously); no backend, RAG, prompt, KB, or API file touched.

## Backend — unchanged, re-verified green
No backend files modified. Fresh run: **79 passed**
`test_hybrid_chat_mode · test_provider_failover · test_graph_pipeline · test_injection_guardrail · ai/documents · api/test_documents_api`.

| Capability | Evidence | Status |
|---|---|---|
| Hybrid RAG | graph pipeline tests pass; live starter prompts return grounded KB answers | ✅ unchanged |
| Runtime Guard | injection-guardrail tests pass (input-modality-independent) | ✅ unchanged |
| Grounding | 12/12 starter prompts `source=knowledge_base` with citations | ✅ unchanged |
| Citation Engine | citations present on live answers (5–6 typical) | ✅ unchanged |
| Ask PDF | document engine + API tests pass (24) | ✅ unchanged |
| Voice | fallback + no-bypass verified; unit test 2/2 | ✅ unchanged |
| Provider Failover | failover + circuit-breaker tests pass (16) | ✅ unchanged |
| Multilingual | language switch drives answers (prior validation) | ✅ unchanged |

## Frontend — sound
- `tsc --noEmit`: **clean**. `vitest tests/voice.test.ts`: **2/2**.
- Full headless flow (login → homepage → Skills4Future Chat → 12 cards → grounded answer → read-aloud): **0 console errors, 0 warnings, 0 page errors**.
- Voice fallbacks re-verified: STT-absent → graceful message; TTS-absent → read-aloud hidden; no crash.

## Additive-only guarantee
The starter cards are presentational: clicking one calls the **existing** `onPick → handleSend` path. No pipeline, guard, threshold, prompt, or retrieval logic was altered. Voice input likewise reuses `handleSend`. There is no new route to the model, so no safeguard can be bypassed.

## Conclusion
**No regression.** Hybrid RAG, Runtime Guard, Grounding, Citation Engine, Ask PDF, Voice, Provider Failover, and Multilingual all remain exactly as verified. The additions are the 12 grounded Skills4Future Quick-Start cards and a completed voice verification.
