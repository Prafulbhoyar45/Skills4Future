# Component Library Report — 2026-07-25

The Skills4Future frontend is built on **shadcn/ui primitives + Tailwind + CSS variables + Framer Motion
+ Lucide** — exactly the stack the brief prescribes. V2 strengthens the shared layer so features compose
from consistent building blocks.

## Primitive inventory (`components/ui/`)

`button` · `input` · `textarea` · `label` · `card` · `badge` · `spinner` · `separator` ·
`status-indicator` · `table` · `tabs` · `tooltip` · `dropdown-menu` · `scroll-area` · `avatar` ·
`skeleton` · `empty-state` · `dialog`

All are variant-driven (CVA), forward refs, and consume design tokens — no hard-coded colours.

## Shared components (`components/shared/`)

- `Brand` — `BrandMark` (gradient tile + Sparkles) and `BrandLockup` (mark + wordmark). Single source of
  brand identity across login / hero / sidebar.
- `Markdown` — renders answer content (headings, lists, code, tables).
- `ThemeToggle` — light/dark switch (stamps `data-theme`).

## V2 changes to the library

### `ui/empty-state.tsx` — elevated (Part 12)
Upgraded the shared primitive: a **gradient icon tile** (`size-12`, brand green→blue), `rounded-2xl`
dashed surface on `bg-muted/20`, semibold title, relaxed-leading description, and an optional
call-to-action slot. Every consumer of `EmptyState` inherits the premium treatment automatically.

### New utility classes (usable by any component) — see `FRONTEND_V2_DESIGN_SYSTEM.md`
`.s4f-glass`, `.s4f-glass-strong`, `.s4f-elevate-sm/md/lg`, `.s4f-focus-glow`, `.s4f-aurora`,
`.s4f-blob`, `.s4f-lift`. These are the reusable "premium" building blocks — components opt in via a
class rather than re-implementing blur/shadow/motion each time.

### New composed component
- `Sidebar → UserCard` — a role-aware profile card (avatar initial + role + active-session dot). Honest:
  it renders only what the JWT carries (role), never a fabricated name/email.

## Consistency guarantees

- **Colour:** only via tokens (`hsl(var(--…))`); light/dark handled centrally.
- **Radius:** `--radius` (16px) with `rounded-2xl/xl/full` conventions.
- **Elevation:** the `.s4f-elevate-*` scale is the single shadow vocabulary.
- **Icons:** Lucide throughout, sized `size-3.5 … size-6` by context.
- **Motion:** Framer `whileHover`/`layoutId` for stateful motion; `.s4f-lift` for simple hover.

## Reusability example (the V2 pattern)

```tsx
// A premium glass card with hover lift, no bespoke CSS:
<div className="s4f-glass s4f-lift s4f-elevate-sm hover:s4f-elevate-md rounded-2xl p-4">…</div>
```

## Verification
Typecheck clean, ESLint 0, vitest 15/15 (incl. `button.test.tsx`, `sidebar.test.tsx`), `next build` ✓.
No new dependency added; bundle unchanged.
