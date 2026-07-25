# Homepage Simplification Report

**Date:** 2026-07-25. The homepage now shows **only genuinely-distinct, implemented features**. Every visible card opens a real capability.

## Before → after
**Before:** 26 cards across 4 categories — 8 KB starters, 8 "AI Study Tools", 4 "Career", 6 "More" (incl. 6 "Soon" cards).

**After:** **4 cards**, each a real feature:

| Card | Opens | Real? |
|---|---|---|
| 💬 Skills4Future Chat | focuses the composer → grounded KB chat with citations | ✅ |
| 📄 Ask a PDF | the Document Workspace (upload → grounded, cited Q&A) | ✅ tested |
| 🎙 Voice Chat | starts the voice dock (Web Speech API) | ✅ |
| 🌐 Multilingual | focuses the EN/हिन्दी/ગુજરાતી switch that drives answer language | ✅ |

## Removed (completely, not replaced with placeholders)
- **Prompt-workflow cards** that merely sent a crafted prompt to General AI: Quiz Generator, Flashcards, Study Notes, Summarizer, Study Planner, Learning Roadmap, Explain Simply, Doubt Solver, Resume Review, Career Advisor, Mock Interview, Email Writer.
- **"Soon" cards** for unimplemented features: Analytics, WhatsApp, Learning Progress, plus the placeholder Translate/Voice tiles.
- The KB-topic starter cards were folded into the existing **starter chips** (still real, KB-grounded quick questions).

## Not shown (not implemented — correctly absent)
**Analytics Dashboard, WhatsApp Integration, LMS Integration** are not built, so they do **not** appear anywhere on the homepage. No "coming soon", no placeholder.

## Design
Minimal and premium: the composer is the primary focus; greeting + real stat pills (conversation/answer counts from the store) + language switch + KB-grounded starter chips + a 2×2 grid of the four real cards. Glassmorphism, gradient accents, spring-animated language pill, dark/light, `prefers-reduced-motion` honoured.

## Verified (headless, real login)
- Feature cards on the homepage: **exactly 4** → `Skills4Future Chat | Ask a PDF | Voice Chat | Multilingual`.
- Removed card titles still present: **NONE**.
- "Soon" badges: **0**.
- Console/page errors: **0**.
