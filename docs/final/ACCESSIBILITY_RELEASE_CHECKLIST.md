# Accessibility Release Checklist — v1.0.0 — 2026-07-25

Part 9. Release gate for accessibility. Method: source audit (automated axe/screen-reader on hardware not
run in this environment — restated at the end). Covers V4's additions.

## Checklist

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Keyboard navigation | ✅ | Real `<button>`/`<form>`/`<a>`; Radix dialogs/menus (trap + `Esc`); Enter/Shift+Enter composer |
| 2 | Focus visibility | ✅ | Global `:focus-visible` outline; unified `ring-2 ring-ring ring-offset-2` on inputs + buttons (V3) |
| 3 | Reduced motion | ✅ | Global `prefers-reduced-motion` clamps ALL animation — incl. skeleton pulse, aurora/blobs, fades; Framer `useReducedMotion()` |
| 4 | ARIA | ✅ | `aria-label` (icon buttons), `aria-pressed`/`aria-selected` (tabs/lang), `aria-expanded` (accordions), `aria-modal`, `aria-busy` (skeletons + Button loading), `aria-hidden` (decoration + skeletons) |
| 5 | Screen-reader labels | ✅ | sr-only composer label; textual source labels; named turns |
| 6 | Contrast | ✅ tokens / ⚠ verify small meta | Light+dark token pairs; `text-[10px]/[11px]` meta flagged for a ratio check |
| 7 | Zoom at 200% | ✅ | `rem`/relative units, `max-w-*` + flex/grid, no fixed-px content widths → reflows without clipping |

## V4-specific accessibility notes
- **Skeletons are correct for AT:** each skeleton wrapper is `aria-hidden aria-busy="true"`, so screen
  readers announce a busy region and skip the placeholder shapes rather than reading meaningless nodes.
  When data arrives, the real, labelled content replaces it.
- **Skeleton pulse honours reduced-motion:** `animate-pulse` is clamped by the global media query — no
  motion for users who opt out; they see a static neutral placeholder.
- **Fade-in on content** (`animate-fade-in`) is opacity-only, one-shot, and also reduced-motion-frozen —
  no vestibular risk, no focus disruption.
- No new interactive control was added in V4, so no new label obligations.

## Pre-launch recommendations (unchanged, honest)
1. axe-core scan per route.
2. Screen-reader smoke test: login → homepage → send → answer → citations → read-aloud; and a
   skeleton→content load on Analytics/My Learning.
3. Contrast-ratio check on `text-[10px]/[11px]` muted meta text (target ≥4.5:1, or ≥3:1 as secondary).

## Gate verdict
**PASS** for release on code-audited criteria. The three pre-launch confirmations above are quick and
recommended, not blockers indicated by any known defect.
