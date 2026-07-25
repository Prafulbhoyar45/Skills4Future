# UX Improvements Report — 2026-07-25

Frontend refinements made in this pass. Scope discipline: **refine, don't redesign** — no layout
rebuilds, no new dependencies, no backend/pipeline/API change. Each change is small, reversible, and
verified against the full gate suite (typecheck, lint, tests, production build).

## Code changes (4 files)

### 1. `features/chat/features.ts` — starter chips corrected
Removed 2 chips that failed live grounding; replaced with 2 verified prompts (see
`REMOVED_PROMPTS_REPORT.md`). Added a documented rationale comment so the "verified against the live
pipeline" contract is visible at the source.

### 2. `features/chat/prompts.ts` — dead code removed
Deleted the never-rendered `CAPABILITIES` list (and its `Capability` interface), which still advertised
an unverified "How do I access the LMS?" prompt. Kept only the verified, rendered `FOLLOWUP_PROMPTS`.
Net: −80 lines of dead, potentially-misleading code.

### 3. `features/chat/MessageBubble.tsx` — touch reachability fix (real defect)
The per-message actions (Copy, Read-aloud, Regenerate, Feedback) were `opacity-0` until `group-hover`.
**Touch devices never fire hover**, so on phones/tablets these controls were invisible and unreachable.
Changed to always-visible on small screens, hover-reveal only where a pointer exists:
`opacity-100 … sm:opacity-0 sm:group-hover:opacity-100 sm:focus-within:opacity-100`.
Desktop behaviour is unchanged; mobile gains access to core actions.

### 4. `features/chat/DocumentWorkspace.tsx` — two refinements
- Same touch-hover fix applied to the per-document **Delete** button (was unreachable on touch).
- Empty state upgraded from a single muted sentence to a structured, on-brand state: gradient icon tile,
  a bold heading, and context-aware helper copy that differs before vs after a document is uploaded
  ("Upload a document to begin" → "Ask anything about your document"). Clearer and more attractive
  without changing the layout.

## Reviewed and intentionally left unchanged (already good)

| Area | Finding |
|---|---|
| Homepage (`WelcomeScreen`) | Already premium: `framer-motion` staged reveals, reduced-motion support, glass cards, gradient text, animated language pill (`layoutId`), sectioned quick-start. No redesign warranted. |
| Chat stream (`ChatView`) | Auto-scroll on new content, typing indicator, streaming caret, error state with Retry, follow-ups after last answer. Solid. |
| Source/citation styling (`MessageBubble`, `SourcesAccordion`) | Green "Knowledge Base" vs blue "General AI" badges with explanatory tooltips; citations guarded to KB answers only. Kept. |
| Empty states — Analytics | `No data available yet.` + honest per-section notes (ephemeral Ask-PDF, unpersisted security/perf metrics). No fabrication. Kept. |
| Empty states — My Learning (LMS) | `No learning data available.` + "No LMS is connected… once your institution links its LMS…". Honest and attractive. Kept. |
| Empty states — Sidebar | "No chats yet — start a new one." / "No chats match your search." Kept. |
| Composer | Auto-resize, Enter/Shift-Enter, sr-only label, grounding reassurance line. Kept. |

## Micro-interactions inventory (existing, verified present)

Hover lift on cards (`whileHover={{ y: -2/-3 }}`), focus-visible borders, copy→check confirmation,
read-aloud pause/resume/stop, undo snackbar on chat delete (6s), animated KB-status pulse dot,
skeleton/loader spinners on async sections. All retained.

## Verification

- `tsc --noEmit`: **clean**
- `eslint .`: **0 problems**
- `vitest`: **15/15 passed**
- `next build`: **✓ 13 routes, 103 kB shared First Load JS**
- Touched files: **0** `console.log` / `debugger` / `TODO`.

## Deployment note (stated honestly)

The running `skills4future-client-1` container runs `next dev` but **bakes source at image-build time
(no bind mount)**, so these source edits are verified but **not yet live in that container**. Deploying
them requires the standard client rebuild + recreate
(`docker compose build client && docker compose up -d --force-recreate client`). No other service is
affected.
