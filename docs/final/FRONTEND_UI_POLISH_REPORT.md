# Frontend UI Polish Report — 2026-07-25

Umbrella report for the frontend polish + Knowledge Base prompt audit. **UI/UX and displayed-prompt
scope only** — no change to Hybrid RAG, Runtime Guard, Citation Engine, Provider Failover, backend,
database, APIs, authentication, or business logic.

## What was done

1. **KB prompt audit (the core mandate).** Every clickable, advertised prompt was executed against the
   **live** chat pipeline as a student. 2 removed, 22 retained, all with executed evidence. See
   `KNOWLEDGE_BASE_PROMPT_AUDIT.md`, `STARTER_CARD_VALIDATION.md`, `REMOVED_PROMPTS_REPORT.md`.
2. **Targeted UI refinement.** 4-file, refine-not-redesign polish + a real touch-reachability bug fix.
   See `UX_IMPROVEMENTS_REPORT.md`.
3. **Empty-state review.** Audited all called-out empty states; improved the Document Workspace one;
   confirmed Analytics / My Learning / Sidebar are already honest and attractive. See Part 7 below.
4. **Responsive + accessibility audit.** Code-level audit with one defect fixed. See
   `RESPONSIVE_AUDIT.md`, `ACCESSIBILITY_REPORT.md`.
5. **Full gate re-run.** typecheck / lint / tests / build all green. See `FINAL_FRONTEND_VALIDATION.md`.

## The central rule, enforced

> The frontend must never advertise a question the KB can't answer today.

Enforced by **testing, not assumption**. Two failure modes were carefully separated:
`unfaithful` (real KB-grounding failure → remove the prompt) vs `provider_unavailable` (transient Groq
quota → infra, not the prompt's fault). Removal decisions used spaced re-runs and same-window control
queries so no prompt was cut for an infra blip and none was kept on a lucky pass.

## Files changed

| File | Change |
|---|---|
| `client/features/chat/features.ts` | Removed 2 ungroundable chips; added 2 verified ones; documented rationale |
| `client/features/chat/prompts.ts` | Deleted dead, unverified `CAPABILITIES`; kept verified `FOLLOWUP_PROMPTS` |
| `client/features/chat/MessageBubble.tsx` | Message actions reachable on touch (was hover-only) |
| `client/features/chat/DocumentWorkspace.tsx` | Delete button touch-reachable; richer empty state |

## Part-by-part status

| Part | Requirement | Status |
|---|---|---|
| 1 | KB audit of every displayed prompt | ✅ done, live |
| 2 | Verify every question (grounded, cited, no abstain/refusal/hallucination) | ✅ 22/22 verified; 2 removed |
| 3 | Remove unsupported topics (AI/ML branch, future/announcements) | ✅ AI/ML chip + duration chip + dead LMS prompt removed |
| 4 | Keep only verified (about/admission/courses/internship/cert/support/FAQ…) | ✅ all present ones verified |
| 5 | Conversation starters grounded + cited in EN/HI/GU, no false guard | ✅ verified (HI→Devanagari, GU→Gujarati) |
| 6 | UI polish (spacing/typography/hover/loading/dark+light/glass/consistency) | ✅ refined; already strong, left premium areas intact |
| 7 | Empty states clear + attractive | ✅ Doc Workspace improved; Analytics/LMS/Sidebar already honest |
| 8 | Chat experience (citations, code, tables, typing, streaming, scroll, input) | ✅ reviewed; touch-action fix; rest solid |
| 9 | Responsiveness (no overflow/clipping/broken layouts) | ✅ code-audited + 1 fix; device lab noted as pending |
| 10 | Accessibility (keyboard/ARIA/focus/contrast/semantics/SR) | ✅ code-audited + 1 fix; axe/SR run noted as pending |
| 11 | Final validation — zero unanswerable displayed prompts | ✅ see `FINAL_FRONTEND_VALIDATION.md` |

## Honesty notes

- **Provider quota** degraded during testing (recurring Groq free-tier limit). This is infra, not a KB
  or frontend defect; it was explicitly separated from grounding failures and never used as a removal
  reason.
- **Device/screen-reader testing** was code-audited, not run on hardware here — stated plainly in the
  respective reports with concrete pre-launch recommendations.
- **Deployment:** the changes are source-verified (full gate suite) but the running client container
  bakes source with no bind mount, so a client rebuild+recreate is required to make them live.
