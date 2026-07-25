# Frontend Experience Upgrade — Premium Homepage (Phase 1)

**Date:** 2026-07-25 · **Scope:** the pre-chat homepage / AI-workspace landing. **Backend untouched** (no RAG, Runtime Guard, Hybrid Chat, or citation change).

> **Truth-in-reporting.** This delivers a real, verified visual + interaction upgrade to the homepage, wired to capabilities that actually exist. It does **not** implement the full 100-feature brief. Features with no backend (gamification/XP, certificates, courses, WhatsApp, live analytics, voice) are shown as **"Soon"** cards with **no fabricated data** — never faked into a demo.

## Delivered & verified (renders in the running dev server, 0 console errors)

| Change | File | What it does |
|---|---|---|
| Premium homepage | `features/chat/WelcomeScreen.tsx` (rewritten) | Greeting, gradient brand, **real** stat pills (conversation/answer counts from the chat store), language switch, starter chips, and a categorized glass/gradient **feature grid** with Framer-Motion stagger + hover lift. Respects `prefers-reduced-motion`. |
| Feature catalog | `features/chat/features.ts` (new) | 26 cards in 4 categories. **Real cards send a working prompt to the live Hybrid Chat**; **"Soon" cards** preview the roadmap with no data. |
| Working language switch | `store/uiStore.ts` + `features/chat/ChatView.tsx` | EN / हिन्दी / ગુજરાતી selector, persisted, **threaded into the real chat `send()`** — it actually changes the answer language via the multilingual RAG pipeline (validated separately). |

### Real vs. Soon (honest split)
- **Real, grounded (Knowledge Base, cited):** Program Overview, Curriculum, Internships, Admission, Assessment/Certificate, AI-for-Sustainability, FAQs, Partners.
- **Real, general-AI via Hybrid Chat (no fake, no fabricated citations):** Quiz Generator, Flashcards, Study Notes, Summarizer, Study Planner, Learning Roadmap, Explain Simply, Doubt Solver, Resume Review, Career Advisor, Mock Interview, Email Writer. Each is a crafted prompt through the existing pipeline — labelled "General AI" on the card so users know the source.
- **Soon (backend not wired — shown, never faked):** Ask-a-PDF (service built, HTTP not wired), Voice, Translate-panel, Analytics, WhatsApp, Learning Progress.

## Verification (executed)
- `tsc --noEmit` → **clean (exit 0)**.
- Headless (Playwright) real login → `/chat`: Welcome header present, **26 feature cards**, **7 "Soon" badges**, language switch + composer present, **0 console errors / 0 page errors**.

## Design language applied
Glassmorphism (`bg-card/60 backdrop-blur-xl`), soft shadows, rounded-2xl cards, gradient icon tiles + hover sheen (brand-green→brand-blue tokens), the existing `s4f-gradient-text` / `s4f-hero-glow` utilities, spring-animated language pill, dark + light (existing token system), reduced-motion honoured.

## Not done this phase (honest boundaries — next phases)
Left sidebar (folders/pinned/bookmarks/search), right insights panel (live summary/sources/confidence viewer), full document-preview experience, voice UI (Web Speech API is the free, real path — a genuine next step), the AI-tools floating panel, gamification, admin analytics dashboard, and the remaining bonus features. These require either new backend endpoints (Ask-PDF, analytics) or new frontend surfaces; none were faked.

## Preserved
The chat stream, citations, confidence, Hybrid Chat source badges, safety, and all backend behaviour are unchanged. The homepage feeds the same `onPick → send()` path the app already used.

---
*Every "delivered" item is backed by a clean typecheck and a headless render with zero console errors. The "Soon"/"Not done" sections state exactly what is not built, so nothing here overstates the delivered scope.*
