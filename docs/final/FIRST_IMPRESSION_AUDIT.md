# First Impression Audit — 2026-07-25

Part 1 + Part 10. Reviews the first-time student experience against the "understand what this is, what to
ask, and where to start within 5 seconds" bar.

## The 5-second test (homepage, `WelcomeScreen`)

| Question | Answered by | Time-to-clarity |
|---|---|---|
| **What is this?** | Brand mark + "Your Skills4Future AI assistant" + "grounded in the official knowledge base, with citations" | immediate |
| **What can I ask?** | 5 verified quick-start chips + 12 grouped quick-start cards (Getting Started / Learning / Support) | immediate |
| **Where do I start?** | The centered composer is the largest, highest-contrast element; "Type below, or use voice." | immediate |

Verdict: **passes.** The primary action (composer) is unmistakable; secondary actions (feature cards,
language switch) are visually subordinate; verified example questions remove the blank-box problem.

## Page rhythm & hierarchy (verified, already sound)
- Vertical rhythm: brand → greeting → sub-line → stat pills → language switch → chips/cards, with
  `py-10 sm:py-16` breathing room and staged entrance reveals.
- The animated aurora/blobs backdrop (V2) is subtle, `aria-hidden`, and reduced-motion-frozen — ambience,
  not distraction.
- Only KB-verified prompts are shown (from the KB audit); the hero never advertises a question the bot
  can't answer.

## First-time journey walkthrough (Part 10)

| Step | Experience | Status |
|---|---|---|
| Login | Branded form, clear single primary ("Sign in"), field validation, unified focus rings | ✅ clear |
| Homepage | 5-second test passes (above) | ✅ clear |
| First question | Click a verified card or type → user bubble appears instantly (optimistic), then thinking state → streamed grounded answer with citations | ✅ smooth |
| Chat continued | Follow-up chips (verified) guide the next question | ✅ guided |
| Ask-PDF | Discoverable via feature card; animated dropzone + clear "Upload a document to begin" empty state | ✅ clear |
| Analytics / My Learning | **Now skeleton-loaded** (V4) — no spinner flash; honest empty states when no data | ✅ improved |
| Settings / Nav | Consistent dialog + role-aware sidebar with UserCard | ✅ consistent |

## Onboarding honesty
There is no fake "tour" or fabricated progress. Onboarding is the verified quick-start cards + the
grounding reassurance copy — real affordances, not theatre. This matches the platform's honesty mandate.

## Findings requiring fixes
**None beyond the V4 loading polish.** The first impression was already strong from prior passes; V4's
skeleton loaders remove the one abrupt moment (data pages) a first-time admin/student could hit.
