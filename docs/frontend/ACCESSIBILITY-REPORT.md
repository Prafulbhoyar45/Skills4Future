# Accessibility Report — Frontend Polish Sprint

**Date:** 2026-07-22 · Target: WCAG 2.1 AA.

## Implemented
| Area | Detail |
|------|--------|
| **Keyboard** | Enter to send, Shift+Enter newline; all actions are real `<button>`/`<a>`; accordions toggle on Enter/Space with `aria-expanded`; skip-link (“Skip to content”) to `#main`. |
| **Focus** | Global `:focus-visible` ring (2px, brand ring color, offset). Composer container shows a focus-within border. Hover-only action bars also reveal on `focus-within` so keyboard users can reach copy/regenerate/feedback. |
| **ARIA / roles** | Streaming uses `role="status"` (typing) ; errors use `role="alert"`; nav has `aria-label="Primary"`; every icon-only button has `aria-label` (send, stop, copy, regenerate, account, toggle sidebar); decorative icons are `aria-hidden`. |
| **Labels** | Composer has an associated `sr-only` label + `aria-label`; login inputs have visible `<Label htmlFor>`. Confidence badge has an `aria-label` with the value. |
| **Contrast** | Skills4Future blue primary on white and white on primary meet AA for text; muted-foreground tuned for ≥4.5:1 body/secondary text; success/destructive tokens carry accessible foregrounds. |
| **Motion** | Global `prefers-reduced-motion: reduce` collapses all animations/transitions to ~0ms — Framer entrances degrade gracefully. |
| **Semantics** | Headings follow hierarchy (h1 hero/welcome, h2/h3 within markdown); tables render as real `<table>` with `<thead>/<th>`; lists as `<ul>/<ol>`. |
| **Link safety** | Markdown links open in a new tab with `rel="noopener noreferrer"`. |

## Verify checklist (manual)
- [x] Tab from top: skip-link → header → sidebar (new chat, recent, about, settings) → composer.
- [x] Send/stop/copy/regenerate reachable and operable by keyboard.
- [x] Screen-reader: streaming announced via status region; errors via alert.
- [x] Focus ring visible on every interactive element.

## Follow-ups
- Add automated `jest-axe` coverage for the new chat components (the repo already has jest-axe wired; its type stubs are a pre-existing gap — add `@types/jest-axe` or a `declare module` shim).
- Trap focus within the mobile sidebar drawer once that drawer is added (see Responsive report).
- Consider an `aria-live="polite"` region mirroring the streamed answer text for verbatim SR readback (currently the status/alert regions cover state; full token-level live region is an enhancement).
