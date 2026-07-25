# Voice Feature — Verification Report

**Date:** 2026-07-25. This report separates **Automated / Headless verification** from **Manual browser + microphone verification** and **Known browser limitations**. Microphone capture was **not** auto-tested and is **not** claimed as such.

## A. Automated / headless verification (executed here)
| Check | Method | Result |
|---|---|---|
| Language → speech-locale mapping (EN/HI/GU) | `vitest tests/voice.test.ts` | ✅ 2/2 (`en-US`/`hi-IN`/`gu-IN`) |
| TypeScript soundness of all voice code | `tsc --noEmit` | ✅ clean |
| Mic button present in chat | headless Playwright (real login) | ✅ |
| **STT unavailable → graceful message, no fake transcript, no crash** | headless with `SpeechRecognition` stripped | ✅ shows "Voice input isn't supported in this browser", 0 page errors |
| **TTS unavailable → Read-Aloud button hidden, no error thrown** | headless with `speechSynthesis` stripped, real answer rendered | ✅ button absent, 0 page errors |
| Read-Aloud present when TTS available | headless (Chromium has synthesis) | ✅ speaker button shown on answers |
| Recognised speech routes through the existing chat | code wiring: `VoiceDock onSubmit={handleSend}` | ✅ same `handleSend` → same `send()` → same `/chat/stream` |
| No console errors/warnings introduced | headless | ✅ 0 / 0 |

## B. Manual browser + microphone verification (REQUIRED — not automatable in CI)
Headless Chromium exposes the Web Speech objects but has **no microphone and no connection to the speech backend**, so live transcription/synthesis **cannot** run in automated CI. The following must be confirmed on a real device and are provided as a manual checklist — **they are not claimed as automatically passing**:

- [ ] **Speech-to-Text** — speak → live interim transcript → final text sent.
- [ ] **Text-to-Speech / Read aloud** — actual audio output.
- [ ] **Push-to-Talk** — click to start, click/Stop to end.
- [ ] **Stop / Pause / Resume** of real playback.
- [ ] **Voice interruption** — Stop mid-utterance; start a new one.
- [ ] **Live transcript** updates while speaking.
- [ ] **English** (`en-US`), **Hindi** (`hi-IN`), **Gujarati** (`gu-IN`) recognition + playback.
- [ ] **Long-answer playback** completes / can be paused.

**Suggested manual pass:** Chrome or Edge (desktop/Android) → grant mic permission → for each language pill (English / हिन्दी / ગુજરાતી): speak a question, confirm transcript + a grounded cited answer, then Read-aloud → Pause → Resume → Stop.

## C. Browser support matrix (documented)
| Browser | Speech-to-Text | Text-to-Speech | Behaviour |
|---|---|---|---|
| **Chrome** (desktop/Android) | ✅ `webkitSpeechRecognition` | ✅ | Full voice |
| **Edge** (Chromium) | ✅ | ✅ | Full voice |
| **Firefox** | ❌ (no SpeechRecognition) | ✅ | Mic shows graceful "not supported"; Read-aloud works |
| **Safari** (macOS/iOS) | ⚠️ partial (recent versions; varies) | ✅ | STT where available, else graceful fallback; Read-aloud works |

In every unsupported case the UI degrades gracefully and never fabricates a transcript or throws.

## D. Safeguards NOT bypassed (verified)
Voice adds **no** new path to the model. Recognised text is handed to the **same** `handleSend` used by typing, which calls the **same** streaming chat endpoint and orchestrator. Therefore Runtime Guard, grounding, citations, Hybrid Chat routing, and provider failover apply **identically** to spoken and typed input — voice cannot bypass them by construction. Backend regression re-run this task: **79 passed** (hybrid chat, provider failover, graph pipeline, injection guardrail, document engine + API). The prompt-injection guardrail test passing confirms Runtime Guard is intact regardless of input modality.

## Conclusion
Voice logic, language mapping, both graceful-fallback requirements, the no-bypass guarantee, and zero-error rendering are **verified automatically**. Live microphone transcription and audio playback in EN/HI/GU are **documented manual QA on a supporting browser** — explicitly not auto-verified, not fabricated.
