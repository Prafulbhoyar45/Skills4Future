# Removed Prompts Report — 2026-07-25

Every prompt removed from the frontend in this audit, with the live evidence that justified it. Nothing
was removed on suspicion — only on repeated, controlled live failure.

## 1. "How long is the internship?" (hub chip)

- **Where:** `client/features/chat/features.ts` → `STARTER_CHIPS`
- **Evidence:** 5 live runs, **0 grounded**. Clean reads returned `abstained · unfaithful`; a paired
  control (`Explain the internship program.`) answered with 6 citations at conf 0.800 in the *same*
  window, proving the KB and provider were healthy.
- **Root cause:** the specific *duration* fact cannot be faithfully grounded in the retrieved context;
  the grounding gate correctly abstains rather than fabricate a number.
- **Action:** removed. Replaced with `What internships are available?` (verified: 6 cits, 0.740).

## 2. "What does the AI/ML track teach?" (hub chip)

- **Where:** `features.ts` → `STARTER_CHIPS`
- **Evidence:** 4 live runs, **0 grounded**, `unfaithful` every time.
- **Root cause:** the KB covers program technologies generically ("About Program") but does not describe
  a distinct **AI/ML track**. Advertising it invites an ungroundable question — this is the "AI/ML
  branch / future course" pattern the task explicitly requires be removed.
- **Action:** removed. Replaced with `How are students assessed?` (verified: 6 cits, 0.781).

## 3. `CAPABILITIES` card list (dead code)

- **Where:** `client/features/chat/prompts.ts`
- **Status:** defined but **never imported or rendered** — `WelcomeScreen` uses `features.ts`, not this
  list (confirmed by repo-wide grep: only self-reference).
- **Why removed anyway:** it still contained an **unverified** prompt — *"How do I access the Learning
  Management System (LMS)?"* — plus stale comments. Dead, potentially-misleading code that a future edit
  could accidentally surface. Deleted so the frontend can never advertise it.
- **Action:** file rewritten to keep only the rendered, verified `FOLLOWUP_PROMPTS`.

## Not removed (explicitly reconsidered and kept)

| Prompt | Why it stayed |
|---|---|
| Tell me about EV Technology. | Stale note called it a coverage gap; **live evidence** shows 5–6 citations, conf 0.607–0.707 under `bge-m3`. Kept. |
| Explain assessments. | One early `unfaithful` was `provider_unavailable` noise; 4/4 grounded on spaced re-test. Kept. |
| Show the training schedule. | Old `prompts.ts` comment claimed it abstained; live run answers with 6 cits, 0.789. Kept. |

## Summary

| Removed | Type | Reason |
|---|---|---|
| How long is the internship? | chip | 0/5 grounded, consistent `unfaithful` |
| What does the AI/ML track teach? | chip | 0/4 grounded, consistent `unfaithful`; unsupported branch |
| `CAPABILITIES` (10 entries incl. LMS-access prompt) | dead code | never rendered + unverified content |

**Net effect on what users see:** 2 chips swapped for 2 verified ones (hub still shows 5). No visible
prompt now leads to an abstention on a healthy provider.
