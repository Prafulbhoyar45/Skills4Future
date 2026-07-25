# Frontend V2 Design System — 2026-07-25

A premium visual language for the Skills4Future AI Chat Agent, built **on top of** the existing
shadcn/ui + Tailwind + CSS-variable foundation — not a replacement. The brand identity (Skills4Future
green `#7AC70C` / blue `#1E4FBF`, 16px radius, green→blue gradient) is preserved; the system adds a
consistent elevation, glass, and motion vocabulary so every surface feels like one product.

> **Scope honesty.** The app was already well-built (tokenized theme, brand gradients, reduced-motion,
> premium scrollbars). V2 is a **cohesive elevation pass**: it upgrades the shared design-language layer
> (which propagates everywhere) plus the highest-visibility surfaces (hero, chat input, sidebar,
> empty-state primitive). It is not a pixel-by-pixel rebuild of all 15 requested areas, and this doc
> states plainly what was elevated vs. reviewed-and-preserved. **No backend / AI / API / auth change.**

## 1. Design tokens (unchanged, documented)

Defined in `styles/globals.css` as HSL CSS variables, light + dark:

| Token group | Examples |
|---|---|
| Brand | `--brand-green`, `--brand-green-strong`, `--brand-blue` |
| Surface | `--background`, `--card`, `--popover`, `--muted`, `--accent` |
| Semantic | `--primary`, `--destructive`, `--success`, `--warning`, `--ring` |
| Geometry | `--radius: 1rem` (16px) |

Dark mode is a full token remap under `:root[data-theme="dark"], .dark`. Every new utility below is
authored against these variables, so both themes and future rebrands are automatic.

## 2. New V2 utility layer (added, additive-only)

All added to the `@layer utilities` block in `globals.css`. Nothing existing was modified.

### Elevation scale — one shadow vocabulary
- `.s4f-elevate-sm` — resting cards, list rows, chips.
- `.s4f-elevate-md` — raised cards, popovers, hovered surfaces.
- `.s4f-elevate-lg` — modals, floating panels.

Layered, low-opacity shadows keyed to `--foreground`, so they read correctly in light and dark.

### Glass surfaces
- `.s4f-glass` — `hsl(var(--card)/0.72)` + `backdrop-blur(12px) saturate(1.4)` + translucent border.
- `.s4f-glass-strong` — heavier blur for overlays/headers.

### Focus glow
- `.s4f-focus-glow:focus-within` — a soft brand ring (`0 0 0 4px brand-green/12%`) + drop shadow for the
  primary composer/inputs. Replaces ad-hoc `focus-within:shadow-md`.

### Animated background
- `.s4f-aurora` — a slow (20s) drifting multi-radial gradient for hero backdrops.
- `.s4f-blob` — a blurred, gently floating decorative blob (16s), always `aria-hidden`.

### Motion helper
- `.s4f-lift` / `.s4f-lift:hover` — consistent `translateY(-2px)` hover elevation with an eased
  transition, for cards that don't already use a Framer `whileHover`.

### Accessibility guarantee
Every animation above is **automatically frozen** by the pre-existing
`@media (prefers-reduced-motion: reduce)` rule (animations clamped to `0.01ms`), so reduced-motion users
get the static, still-premium frame. No per-component guard needed.

## 3. Spacing, radius, typography — consistency rules

- **Radius:** cards `rounded-2xl` (1rem), pills/inputs `rounded-xl`, chips `rounded-full`. Driven by
  `--radius`.
- **Spacing rhythm:** section gaps `space-y-5/6`, card padding `p-3/p-4`, page gutters `px-4`.
- **Type hierarchy:** hero `text-2xl → sm:text-4xl` semibold tracking-tight; section labels
  `text-xs font-semibold uppercase tracking-wider text-muted-foreground`; body `text-[15px] leading-7`;
  metadata `text-[11px]`.
- **Gradients used sparingly** (per the brief's "don't overuse gradients"): brand mark, hero aurora,
  gradient text on the greeting, and icon tiles — nowhere on large flat fills.

## 4. What was elevated vs. preserved

| Area | V2 action |
|---|---|
| Design-language layer (`globals.css`) | **Elevated** — glass, elevation, aurora, blobs, focus-glow, lift |
| Homepage hero (`WelcomeScreen`) | **Elevated** — animated aurora + floating blobs backdrop |
| Chat input (`MessageComposer`) | **Elevated** — glass surface, focus glow, send micro-interaction |
| Sidebar (`Sidebar`) | **Elevated** — user profile card, elevation on status card |
| Empty-state primitive (`ui/empty-state`) | **Elevated** — gradient icon tile, softer surface |
| Message bubbles, citations, source badges | **Preserved** — already premium; touch-reachability fixed in prior pass |
| Analytics / My Learning / Document Workspace | **Preserved** — already tokenized, glassy, honest empty states |

## 5. Files changed (V2)

- `styles/globals.css` — utility + keyframe additions (additive)
- `features/chat/WelcomeScreen.tsx` — hero backdrop
- `features/chat/MessageComposer.tsx` — glass input + send interaction
- `components/layout/Sidebar.tsx` — user profile card
- `components/ui/empty-state.tsx` — elevated primitive

## 6. Verification

`tsc` clean · ESLint 0 · vitest 15/15 · `next build` ✓ 13 routes · **shared First Load JS unchanged at
103 kB** (CSS utilities + small JSX, no new dependencies). See `FINAL_FRONTEND_SIGNOFF.md`.
