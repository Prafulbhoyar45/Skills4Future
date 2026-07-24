# Accessibility Report — Skills4Future Frontend v2

**Date:** 2026-07-22 · Target: WCAG 2.1 AA.

## Implemented
| Area | Detail |
|------|--------|
| **Contrast** | Rebrand deliberately uses **dark text on the bright lime green** (`--primary-foreground` = `120 45% 11%`) — white-on-#7AC70C fails AA, dark-on-green passes comfortably. `brand-green-strong` used for green text on light surfaces. Muted text tuned ≥4.5:1. |
| **Keyboard** | All actions are real `<button>`/`<a>`; Enter-to-send / Shift+Enter; dialogs (rename/delete/settings/about) are focus-trapped Radix dialogs closable via Esc; dropdown menus keyboard-operable; skip-link to `#main`. |
| **Focus** | Global `:focus-visible` ring (brand green). Hover-only action bars (copy/regenerate/thumbs, chat row menu) also reveal on `focus-within` so keyboard users reach them. Rename input `autoFocus`. |
| **ARIA / roles** | `aria-label` on every icon-only control (New chat, search, chat options, send/stop, copy, regenerate, thumbs, account, sidebar toggle); streaming/typing use `role="status"`; errors `role="alert"`; undo snackbar `role="status"`; nav `aria-label="Primary"`; decorative icons `aria-hidden`. |
| **Unicode / direction** | Answer + user bubbles use `dir="auto"` so Hindi/Gujarati render correctly. |
| **Motion** | `prefers-reduced-motion: reduce` collapses all animations to ~0ms. |
| **Semantics** | Heading hierarchy (h1 hero/welcome, h2/h3 in markdown); real `<table>`/`<ul>`/`<ol>`; markdown links `rel="noopener noreferrer"`. |

## Manual checklist
- [x] Tab order: skip-link → header → sidebar (new/search/list/menus) → composer.
- [x] Delete/rename/settings dialogs operable and dismissable by keyboard.
- [x] Undo snackbar reachable; focus ring visible throughout.

## Follow-ups
- Add automated `jest-axe` coverage for the new dialogs (stubs pre-existing).
- Mobile sidebar drawer focus-trap once the phone drawer lands (see Responsive report).
