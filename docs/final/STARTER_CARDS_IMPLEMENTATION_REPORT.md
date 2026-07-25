# Skills4Future Quick-Start Cards — Implementation Report

**Date:** 2026-07-25. The homepage stays clean (4 real feature cards); clicking **Skills4Future Chat** reveals the 12 official Quick-Start starter cards. Each sends a real prompt that returns a **grounded** Skills4Future answer.

## Behaviour
- Homepage (empty chat) shows the **4 feature cards** (Skills4Future Chat · Ask a PDF · Voice Chat · Multilingual).
- Click **💬 Skills4Future Chat** → the view switches to **Quick Start**, showing the 12 starter cards (with an "← All features" back link).
- Click any card → its prompt is sent to the live chat → conversation begins → **the cards disappear** (the empty-state welcome unmounts once a turn exists), exactly like ChatGPT's suggested prompts.
- Starting a **brand-new conversation** returns to the empty state (hub); Skills4Future Chat re-opens the Quick-Start cards.

## The 12 cards → prompts → verified grounding
All 12 prompts were run through the live pipeline **before shipping**; every one returned `source=knowledge_base`, `outcome=answered`, with citations (against KB v4).

| Card | Prompt sent | Source | Citations |
|---|---|---|---|
| 📘 About Skills4Future | Tell me about Skills4Future. | knowledge_base | 6 |
| 📚 Courses & Curriculum | What courses are available? | knowledge_base | 6 |
| 🎓 Internship Program | Explain the internship program. | knowledge_base | 6 |
| 📝 Admission Process | Explain the admission process. | knowledge_base | 6 |
| 🏆 Certifications | Tell me about certificates. | knowledge_base | 5 |
| 📖 Assessments | Explain the assessment process. | knowledge_base | 6 |
| 📅 Training Schedule | Show the training schedule. | knowledge_base | 6 |
| ❓ Frequently Asked Questions | Show frequently asked questions. | knowledge_base | 1 |
| 👨‍🎓 Student Support | What student support is available? | knowledge_base | 6 |
| 👨‍🏫 Trainer Support | What trainer support is available? | knowledge_base | 6 |
| 🌱 AI for Sustainable Development | Explain AI for Sustainable Development. | knowledge_base | 6 |
| ⚡ EV Technology | Tell me about EV Technology. | knowledge_base | 6 |

> **Note:** *EV Technology* and *Training Schedule* were removed in an earlier phase because the **then-current** KB did not cover them. The current **KB v4 (website corpus) covers all 12**, verified above — so they are included and genuinely grounded, not placeholders.

## Files
- `client/features/chat/features.ts` — `STARTER_CARDS` (icon, title, prompt) ×12.
- `client/features/chat/WelcomeScreen.tsx` — hub/quickstart mode; `QuickStartCard`; "Skills4Future Chat" opens quickstart; "All features" returns to hub.

## UI
Glass cards (`bg-card/60 backdrop-blur-xl`), gradient icon tiles, hover lift + soft shadow, responsive 2-col (mobile) → 3-col (desktop) grid, dark + light via the token system, `focus-visible` ring for keyboard use (each card is a real `<button>`), reduced-motion honoured. Every card carries the exact prompt as its `title` tooltip.

## Verified (headless, real login)
- 4 feature cards on the homepage; **12/12** quick-start cards after clicking Skills4Future Chat (all titles incl. Training Schedule + EV Technology).
- "About Skills4Future" click → **prompt sent** → **Knowledge Base grounded answer**.
- Cards **disappear after chatting**; back link returns to the 4-card hub.
- **0 console errors, 0 warnings.**
