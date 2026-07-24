# Accessibility Guide

Targets WCAG 2.1 AA (SRS NFR-10).

- **Keyboard:** all interactive elements reachable/operable; Enter submits the composer (Shift+Enter
  newline); Radix primitives provide menu/dialog/tab keyboard semantics.
- **ARIA & SR:** labelled controls (`aria-label`, `<Label>`), `role="status"/"alert"` for live
  regions (streaming/errors), `sr-only` text, skip-to-content link, `aria-current` on active nav.
- **Focus:** visible focus rings (`:focus-visible`), focus trapped in dialogs (Radix).
- **Motion:** `prefers-reduced-motion` disables animations globally.
- **Contrast:** design tokens chosen for AA contrast in light + dark.
- **Testing:** `jest-axe` in component tests (e.g. Button) asserts no violations.
