# Voice Interaction — Implementation Report

**Date:** 2026-07-25 · **Scope:** frontend only (browser-native Web Speech API). No backend, RAG, Runtime Guard, grounding, or citation change. No paid cloud speech provider.

## What was built
| Piece | File | Responsibility |
|---|---|---|
| Voice hook | `client/hooks/useVoice.ts` (new) | `useSpeechToText` (STT), `useTextToSpeech` (TTS), `useVoiceSupport` (runtime detection). BCP-47 locale map EN→`en-US`, HI→`hi-IN`, GU→`gu-IN`. |
| Floating mic dock | `client/features/chat/VoiceDock.tsx` (new) | Push-to-talk mic → expands to a listening panel with wave animation, live interim transcript, "Stop & send". On final result the text is sent to the **real chat** (`handleSend`). |
| Read-aloud | `client/features/chat/MessageBubble.tsx` (`ReadAloud`) | Speaker button on assistant answers → speak / pause / resume / stop, in the selected language. |
| Wiring | `client/features/chat/ChatView.tsx`, `client/store/uiStore.ts` | Dock mounted above the composer; a `voiceRequestId` signal lets the homepage "Voice Chat" card start listening. |

## Capabilities delivered
- **Speech-to-Text** (SpeechRecognition / webkitSpeechRecognition), interim + final results → live transcript.
- **Text-to-Speech** (speechSynthesis) with language-appropriate voice selection.
- **Push-to-talk** (click to start, click/Stop to end).
- **Read answer aloud** with **pause / resume / stop**.
- **Language-aware** speech for **English / Hindi / Gujarati**, driven by the existing language switch.
- Voice input flows through the **same Hybrid RAG pipeline** as typed input — grounding, citations and Hybrid Chat are unchanged; voice is just another way to enter/hear text.

## Graceful degradation (no fabrication)
Support is detected at runtime. If the browser has **no SpeechRecognition** (e.g. Firefox, older Safari), the mic shows *"Voice input isn't supported in this browser…"* instead of a fake transcript. If there is **no speechSynthesis**, the read-aloud button simply does not render (never a dead control). Nothing is simulated.

## Browser support (honest)
Web Speech **recognition** is a Chromium feature — works in **Chrome / Edge (desktop & Android)**; Firefox and iOS Safari have limited/no support and hit the graceful fallback. **Synthesis** is broadly supported. Because recognition needs a real microphone + Google's speech backend, it **cannot be exercised in headless CI** — see `VOICE_VALIDATION_REPORT.md` for what was and wasn't machine-verified.

## Accessibility
Buttons carry `aria-label`/`aria-pressed`; the listening panel is `role="status" aria-live="polite"`; animations honour `prefers-reduced-motion` (wave/entrance disabled). Keyboard: the composer keeps Enter-to-send.
