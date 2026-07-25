# UI Regression Report — Voice + Homepage Simplification

**Date:** 2026-07-25. Confirms the voice feature and homepage cleanup did **not** alter any verified production capability.

## Scope of change
Frontend only. Files touched: `hooks/useVoice.ts` (new), `features/chat/VoiceDock.tsx` (new), `features/chat/features.ts` (reduced to 4 real cards), `features/chat/WelcomeScreen.tsx` (minimal redesign), `features/chat/MessageBubble.tsx` (+read-aloud), `features/chat/ChatView.tsx` (+mount VoiceDock), `store/uiStore.ts` (+`voiceRequestId`), `tests/voice.test.ts` (new). **No backend, RAG, prompt, KB, or API file changed.**

## Backend — unchanged, re-verified green
No backend files were modified this task. Fresh run: **79 passed**
`tests/ai/test_hybrid_chat_mode.py · test_provider_failover.py · test_graph_pipeline.py · ai/documents · api/test_documents_api.py · test_injection_guardrail.py`.

| Capability | Status |
|---|---|
| Hybrid RAG / grounding / Runtime Guard | unchanged — graph & guardrail tests pass |
| Citation engine | unchanged |
| Hybrid Chat routing | unchanged — hybrid tests pass |
| Provider failover / circuit breakers | unchanged — failover tests pass |
| Knowledge Base | unchanged |
| Ask-PDF (Document Intelligence) | unchanged — engine + API tests pass |

## Frontend — sound
- `tsc --noEmit`: **clean**.
- `vitest tests/voice.test.ts`: **2/2 pass**.
- Headless (real login): homepage renders with **exactly 4 real cards**, **0 removed cards**, **0 "Soon"**, mic present, **0 console/page errors**.
- Ask-PDF workspace (verified in the prior phase) is unaffected — same code path, still opens from the "Ask a PDF" card.
- The chat send path (`handleSend`) is unchanged; voice input calls the **same** `handleSend`, so grounding/citations/Hybrid Chat behave identically whether input is typed or spoken.

## Additive-only guarantees
- Voice is a new input/output modality layered on the existing chat — it does not intercept, transform, or bypass the pipeline.
- The homepage change is presentational (which cards show) + wiring to already-existing actions (focus composer, open workspace, start voice, focus language switch).
- `AnswerSource`, grounding thresholds, retrieval, and prompts were not touched.

## Conclusion
**No regression.** Hybrid RAG, Grounding, Runtime Guard, Citations, Ask-PDF, Knowledge Base, and Provider Failover remain exactly as verified. The additions are a browser-native voice modality and a simpler, all-real homepage.
