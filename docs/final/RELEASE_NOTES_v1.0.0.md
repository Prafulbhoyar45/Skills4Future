# Release Notes — Skills4Future AI Assistant v1.0.0

**Date:** 2026-07-25 · First production release.

## Highlights
- **Hybrid RAG** grounded-or-abstain chat with **verified citations** and a **Runtime Guard** (prompt-injection/jailbreak protection).
- **Multilingual** — English / Hindi / Gujarati, auto-detected or selected; citations preserved.
- **Ask a PDF** — upload PDF/DOCX/TXT/MD/PPTX and ask grounded, cited questions; session-isolated.
- **Voice** — browser-native speech-to-text + read-aloud (Chrome/Edge), graceful fallback elsewhere.
- **Premium homepage** with 12 grounded Skills4Future quick-start prompts.
- **Analytics dashboard** (admin) — real data + honest empty states; system health; channel + LMS panels.
- **Provider failover** — priority `(provider, model)` chain with per-target **circuit breakers**; provider outages surface an honest "temporarily unavailable" message, never a false "not in the knowledge base".
- **WhatsApp channel** and **LMS integration layer** — thin adapters reusing the one AI pipeline (activate with credentials).

## Known limitations / operational notes
- **Generation quota:** the deployed default `llama-3.1-8b-instant` occasionally omits citation markers; the Groq free tier enforces low per-model daily caps. **For production, provision a paid tier (or add a local Ollama generation target).** The certified `openai/gpt-oss-120b` needs a paid tier for its 2,000-token/day free cap.
- **WhatsApp / LMS:** integration layers are implemented and locally verified; **live end-to-end validation is pending external credentials** ("Integration layer verified. Live production validation pending external credentials.").
- **Load testing:** not executed here (no load environment); recommended before high-traffic launch.
- **EV Technology** KB coverage is thin — that one starter card routes to the KB but may return few citations (content-enrichment item).

## Changes in this release
Authorized test updates (embedding dimension 1536→1024, deployed bge-m3) and a behaviour-preserving router layering refactor. No feature/pipeline/schema changes.
