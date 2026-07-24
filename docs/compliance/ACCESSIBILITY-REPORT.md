# Accessibility Report — RC1 (SRS NFR-10, WCAG 2.1 AA target)

| Area | Implementation | Status |
|------|----------------|--------|
| Keyboard navigation | Radix primitives; Enter-to-send; focusable controls | ✅ |
| ARIA & screen reader | aria-labels, roles (status/alert), sr-only, skip-link, aria-current nav | ✅ |
| Focus management | visible `:focus-visible` rings; dialog focus trap | ✅ |
| Reduced motion | global `prefers-reduced-motion` disables animation | ✅ |
| Color contrast | design tokens chosen for AA in light + dark | ✅ (verify with Lighthouse) |
| Automated a11y test | `jest-axe` in component tests | ✅ |

**Deferred (staging):** full Lighthouse/axe run against the built app; manual SR pass.
**Recommendation:** on track for AA; complete the staging audit before Full GO.
