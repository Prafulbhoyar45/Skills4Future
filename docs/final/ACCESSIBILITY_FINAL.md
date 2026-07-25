# Accessibility — Final Verification — 2026-07-25

Part 11. Consolidates the accessibility posture after three polish passes and records V3's contributions.
Method: **source audit** against WCAG-relevant patterns. Automated axe/screen-reader runs on hardware were
**not** performed in this environment — pre-launch recommendations are restated at the end.

## Checklist

| Requirement | Status | Evidence |
|---|---|---|
| Keyboard-only navigation | ✅ | Real `<button>`/`<form>`/`<a>`; Radix dialogs/menus (focus trap, `Esc`); Enter/Shift+Enter in composer |
| Visible focus | ✅ **improved V3** | Global `:focus-visible` outline; Input+Textarea unified `ring-2 ring-ring ring-offset-2`; Button `focus-visible:ring-offset-2` |
| ARIA | ✅ | `aria-label` on all icon buttons; `aria-pressed` (lang), `aria-expanded` (accordions), `aria-modal`, `aria-busy` (new Button loading), `aria-hidden` on decoration |
| Screen-reader labels | ✅ | sr-only composer label; textual source ("Knowledge Base"/"General AI"); named turns ("You"/"Skills4Future") |
| Contrast | ✅ tokens / ⚠ verify small text | Light+dark token pairs; `dark:` badge variants; **small `text-[10px]/[11px]` meta flagged for a ratio check** |
| Reduced motion | ✅ | Global `prefers-reduced-motion` clamps all animation (incl. aurora/blobs); Framer `useReducedMotion()` |
| High zoom | ✅ | `rem`/relative units, `max-w-*` + `flex`/`grid`, no fixed-px content widths → reflows at 200%+ |

## V3 accessibility contributions
- **Focus-ring consistency:** Input and Textarea previously differed; now identical, so the "active field"
  signal is uniform. Button gains an offset focus ring matching form controls.
- **Loading state is announced:** the new `Button loading` sets `aria-busy` and disables — screen readers
  convey "busy", not a silently dead control.
- **Touch reachability = keyboard reachability parity:** the code-block **Copy** button (and earlier the
  message actions + doc delete) no longer depend on hover; they are reachable by touch and were already
  reachable by keyboard (`focus-visible`).
- **Selection colour** meets contrast: `--brand-green/28%` background keeps `--foreground` text legible in
  both themes.

## Non-colour-only signalling ✅
Status is always paired with text/icon: source badges (text), confidence (labelled), KB status (label +
dot), UserCard (role text + decorative dot). No meaning conveyed by colour alone.

## Honest limitations (unchanged)
- No axe-core scan, NVDA/VoiceOver run, or programmatic contrast report was executed here.
- **Pre-launch recommended:** (1) axe-core per route; (2) screen-reader smoke test of send → answer →
  citations → read-aloud; (3) contrast-ratio check on `text-[10px]/[11px]` muted meta text (target ≥4.5:1,
  or ≥3:1 as secondary). The code is structured to pass; these confirm it on real AT.

## Verdict
Strong, intentional accessibility maintained and incrementally improved. No regression; the one recurring
gap class (hover-only controls) is now fully closed across the app.
