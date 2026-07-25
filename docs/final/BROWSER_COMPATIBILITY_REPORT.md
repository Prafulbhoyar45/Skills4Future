# Browser Compatibility Report — Voice

**Date:** 2026-07-25. Web Speech API support and the app's fallback behaviour per browser. Fallbacks were verified by stripping the APIs in a headless browser; live per-browser device testing is the documented manual step.

## Support matrix
| Browser | Speech-to-Text (`SpeechRecognition`) | Text-to-Speech (`speechSynthesis`) | App behaviour |
|---|---|---|---|
| **Chrome** (desktop / Android) | ✅ `webkitSpeechRecognition` | ✅ | Full voice: mic + read-aloud |
| **Edge** (Chromium) | ✅ | ✅ | Full voice |
| **Firefox** | ❌ not implemented | ✅ | Mic shows graceful "not supported"; read-aloud works |
| **Safari** (macOS / iOS) | ⚠️ partial / version-dependent | ✅ | STT where available, else graceful fallback; read-aloud works |

## Fallback behaviour (verified headless)
- **No `SpeechRecognition`** → clicking the mic shows **"Voice input isn't supported in this browser."** — no fake transcript, **no crash** (0 page errors). Verified by removing the API.
- **No `speechSynthesis`** → the **Read-Aloud button is hidden**; answers render normally with **no thrown error**. Verified by removing the API while an answer was shown.

## Known limitations (honest)
- **Recognition** depends on Chromium's cloud speech backend; it does not work offline and is unavailable in Firefox and inconsistent in Safari — those users get the graceful message and can still type + use read-aloud.
- **Recognition accuracy** for Hindi (`hi-IN`) and Gujarati (`gu-IN`) depends on the browser/OS speech engine and the microphone; this is device-dependent and part of manual QA.
- Headless CI cannot exercise a real microphone, so **live transcription per browser is manual QA**, not automated (see VOICE_PRODUCTION_VERIFICATION).

## Manual per-browser checklist
- [ ] Chrome desktop: mic → EN/HI/GU → grounded answers; read-aloud + pause/resume/stop.
- [ ] Edge: same.
- [ ] Firefox: mic → graceful "not supported"; read-aloud works.
- [ ] Safari (macOS + iOS): mic where supported → transcript; else graceful message; read-aloud works.
