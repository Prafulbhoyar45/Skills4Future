# Design System Report — Skills4Future

**Date:** 2026-07-22

## Brand tokens (HSL CSS variables, light + dark)
| Token | Light | Meaning |
|-------|-------|---------|
| `--brand-green` | `85 89% 41%` | **#7AC70C** — Skills4Future green (primary) |
| `--brand-green-strong` | `88 90% 33%` | accessible green for text/icons on light surfaces |
| `--brand-blue` | `222 73% 43%` | **#1E4FBF** — Skills4Future blue (secondary/gradient) |
| `--primary` | green | buttons, active states, focus ring |
| `--primary-foreground` | `120 45% 11%` | **dark text on lime green** → AA contrast (avoids illegible white-on-lime) |
| `--background` | `0 0% 100%` | pure white |
| `--muted` | `108 33% 97%` | **#F8FBF6** secondary background |
| `--radius` | `1rem` | 16px rounded corners (premium) |

Dark mode mirrors the palette (green lifted to `85 72% 52%`, brand-blue `222 80% 62%`).

## Utilities
- `.s4f-brand-gradient` — green→blue (mark, login panel).
- `.s4f-gradient-text` — green→blue clipped text (headings).
- `.s4f-hero-glow` / `.s4f-surface-grid` — subtle brand ambiance (no glassmorphism overload).
- Custom thin scrollbars; motion keyframes (`fade-in-up`, typing dots, shimmer) with `prefers-reduced-motion` off-switch.

## Typography & shape
- System sans stack; clear hierarchy (hero `text-6xl`, welcome `text-3xl`, message 15px/28px, meta 11–12px).
- Rounded language: cards `rounded-2xl` (16px), buttons `rounded-xl/2xl`, pills `rounded-full`.
- Shadows: `shadow-sm`/`shadow-md` only — soft, never heavy.

## Iconography
- **Lucide** exclusively, consistent sizing (16–20px). Each capability + feature has a semantic icon.

## Components (shadcn/ui base, brand-skinned)
Button, Input, Textarea, Card, Badge, Dialog (+ new `DialogFooter`), DropdownMenu, Avatar, Separator,
Skeleton, Tooltip, plus app components: `BrandMark`/`BrandLockup`, `Markdown`, `CitationCard`,
`SourcesAccordion`, `WelcomeScreen`, `SuggestedFollowups`, `MessageBubble`, `MessageComposer`,
`SettingsDialog`.

## Consistency
One color system, one radius scale, one icon set, one motion vocabulary — applied across landing,
login, chat, sidebar, header, dialogs. The result reads as a single, official Skills4Future product.
