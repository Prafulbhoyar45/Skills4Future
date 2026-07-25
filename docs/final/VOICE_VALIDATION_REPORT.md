# Voice — Validation Report

**Date:** 2026-07-25. Distinguishes clearly between what was **machine-verified** here and what **requires a real browser + microphone** (and is therefore not auto-testable in headless CI). Nothing is claimed as passing without evidence.

## Machine-verified (executed)
| Check | Method | Result |
|---|---|---|
| Language → speech-locale mapping (EN/HI/GU) | `vitest tests/voice.test.ts` | ✅ 2/2 pass (`en-US` / `hi-IN` / `gu-IN`; exactly 3 languages) |
| TypeScript soundness of all voice code | `tsc --noEmit` | ✅ clean (exit 0) |
| Mic button renders on the homepage | headless Playwright (real login) | ✅ present |
| Voice Chat card starts the dock (supported browser) | headless (Chromium ships `webkitSpeechRecognition`) | ✅ listening panel opens |
| **Graceful fallback** when recognition API absent | headless with `SpeechRecognition` stripped (Firefox/Safari sim) | ✅ shows "not supported" note, **no crash** (0 page errors) |
| No console/page errors introduced | headless | ✅ 0 errors |

## Requires a real browser + microphone (not auto-testable in headless)
Headless Chromium exposes the Web Speech objects but has **no microphone and no connection to the speech backend**, so actual transcription cannot run in CI. The following are implemented against the standard Web Speech API with correct locale handling, and must be confirmed on a supporting device (Chrome/Edge desktop or Android):

- **English speech → transcript → grounded answer** (locale `en-US`).
- **Hindi speech** (`hi-IN`) and **Gujarati speech** (`gu-IN`).
- **Speech interruption** (Stop mid-utterance) and **long-answer playback** via read-aloud.
- **Read aloud / pause / resume / stop** actually voicing audio.

This boundary is stated rather than papered over — headless "passing" speech would be fabricated.

## Manual QA checklist (for a supporting browser)
1. Chrome/Edge → homepage → click the mic → grant permission → speak an English question → verify transcript then a grounded, cited answer.
2. Switch the language pill to हिन्दी, repeat in Hindi; then ગુજરાતી in Gujarati.
3. On an answer, click the speaker → hear it; test Pause/Resume/Stop.
4. Firefox → click mic → confirm the graceful "not supported" message (no error).

## Summary
Voice logic, support detection, graceful fallback, and UI are verified. Live audio transcription/synthesis is browser-and-mic dependent and left as documented manual QA — not asserted as automated-passing.
