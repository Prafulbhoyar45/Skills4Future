# Design System Consistency — Final Audit — 2026-07-25

Part 14. Verifies every component draws from one system: spacing, radius, elevation, motion timing,
colour tokens, typography, and interaction patterns.

## 1. Colour — single source of truth ✅
All colour is `hsl(var(--token))` from `styles/globals.css` (light + dark remap). No hex/rgb literals in
components except brand-alpha decorations (`hsl(var(--brand-*)/α)`). New `::selection` uses
`--brand-green`. Semantic colours (success/destructive/warning) pair with icons/text, never colour-alone.

## 2. Radius scale ✅
`--radius: 1rem`. Convention: cards/modals `rounded-2xl`, inputs/pills/buttons `rounded-xl`/`rounded-md`,
chips/avatars `rounded-full`. No stray arbitrary radii.

## 3. Elevation scale ✅
`.s4f-elevate-sm/md/lg` is the shadow vocabulary (introduced V2), now applied to sidebar cards; shadcn
`shadow-sm` remains for base cards. One layered, token-keyed shadow language across light/dark.

## 4. Motion timing ✅ (tightened this pass)
| Bucket | Timing |
|---|---|
| Interaction feedback (buttons, hovers) | **150ms** (`duration-150`, `active:scale-[0.98]`) |
| Card hover lift (`.s4f-lift`, Framer `whileHover`) | ~200–240ms eased |
| Entrance reveals (Framer `rise`) | 340ms eased (staged, one-shot) |
| Ambient background (aurora/blobs) | 16–20s (decorative, reduced-motion-frozen) |

Interaction transitions are ≤250ms per the brief. Entrance reveals (340ms, one-shot, non-blocking) are
documented as intentional and are frozen under `prefers-reduced-motion`.

## 5. Typography ✅
One scale (see `VISUAL_HIERARCHY_AUDIT.md`). `--font-sans` / `--font-mono` tokens; Markdown headings map
to the same weights/tracking as page headings.

## 6. Interaction patterns ✅ (standardized this pass)
- **Buttons:** all variants share hover/focus/pressed/disabled/loading via the `Button` primitive.
- **Focus rings:** Input + Textarea now identical (`ring-2 ring-ring ring-offset-2`); global
  `:focus-visible` outline for everything else. One focus language.
- **Icon-action buttons:** ghost, `size-7`, reveal on hover/focus, **visible on touch** (message actions,
  code copy, doc delete) — now uniformly applied.
- **Overlays:** Radix/shadcn `dialog`/`dropdown`/`tooltip` — consistent enter/exit + focus trap + `Esc`.

## 7. Icons ✅ (Part 5)
**Lucide throughout** — a single icon family, so stroke width and visual weight are uniform by
construction. Sizing is contextual and consistent: `size-3`–`size-3.5` inline/meta, `size-4` buttons/nav,
`size-5`–`size-6` feature tiles/empty-state icons. No mixed icon sets (no Font Awesome/Heroicons/emoji as
UI icons). Decorative icons are `aria-hidden`.

## Consistency matrix

| Dimension | Source of truth | Consistent? |
|---|---|---|
| Colour | CSS variables | ✅ |
| Radius | `--radius` + conventions | ✅ |
| Elevation | `.s4f-elevate-*` + `shadow-sm` | ✅ |
| Motion | `duration-150` interactions; documented entrance/ambient | ✅ |
| Typography | one type scale + font tokens | ✅ |
| Icons | Lucide only | ✅ |
| Interaction states | `Button` primitive + shared focus ring | ✅ (standardized V3) |

## Residual notes (honest)
- A few feature components still hand-roll `Loader2` spinners inline rather than using the new
  `Button loading` prop. They are visually identical (same Lucide spinner, same size) so there is **no
  visible inconsistency**; migrating them to the prop is a mechanical cleanup, not a defect, and was left
  out of V3 to avoid touching many files for zero visual change.
- Base `Card` uses `shadow-sm`; premium surfaces use `.s4f-elevate-*`. Both are intentional tiers, not a
  conflict.
