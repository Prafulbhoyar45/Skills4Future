# Accessibility Report — 2026-07-25

Method: **code audit** of the shipped components against WCAG-relevant patterns (keyboard, ARIA, focus,
semantics, motion). Automated axe/screen-reader passes were **not** run in this environment; this reports
what is verifiably in the source, plus one improvement made.

## Semantic HTML

| Element | Usage |
|---|---|
| `<nav aria-label="Primary">` | Sidebar + role-aware nav |
| `<header>` / `<h1>`/`<h2>`/`<h3>` | Homepage, My Learning, Analytics, quick-start sections (`<section aria-label>`) |
| `<button>` / `<form>` / `<label>` | All interactive controls are real buttons/forms, not click-`div`s (composer, chips, cards, dialogs) |
| `role="dialog" aria-modal="true"` | Document Workspace + shadcn dialogs |
| `role="alert"` | Chat error, LMS error, Document Workspace error |
| `role="status"` | Undo snackbar |

## Keyboard & focus

- Composer: `Enter` sends, `Shift+Enter` newline; submit button is a real `<button type="submit">`.
- Chat search, rename dialog: `Enter` commits; dialogs use shadcn/Radix primitives (focus trap + `Esc`).
- `focus-visible:` outline/border styles present on cards, feature tiles, quick-start cards, composer
  container (`focus-within:border-primary/40`).
- **Improvement:** message actions previously appeared only on hover — keyboard/`focus-within` already
  revealed them, but **touch users had no path**. Now visible on mobile and still `focus-within`-revealed
  on desktop, so pointer, keyboard, and touch users all reach Copy/Read-aloud/Regenerate/Feedback.

## ARIA labels (present in source)

`aria-label` on: Send/Stop, Copy answer, Read answer aloud / Pause / Resume / Stop reading, Regenerate
answer, Chat options, Search chats, Delete, Include-document checkboxes (`Include {name}`), language pill
(`aria-pressed`), Close buttons, "Message Skills4Future AI" textarea, sr-only `<label for="composer">`.
Decorative icons/blur layers marked `aria-hidden`.

## Screen-reader considerations

- Answer source is conveyed **textually** ("Knowledge Base" / "General AI") with descriptive `title`
  tooltips — not by colour alone.
- Confidence is a labelled component, not a bare colour bar.
- User vs assistant turns are distinguished by avatar text ("You") and a named "Skills4Future" heading,
  not only layout.

## Colour & contrast

- Theme tokens drive light/dark via CSS variables; badges use `dark:` variants
  (e.g. `text-emerald-700 dark:text-emerald-300`) to maintain contrast in both themes.
- Status/semantic colours (success, destructive, brand) are paired with icons/text, so meaning is never
  colour-only.
- **Not measured here:** exact contrast ratios for muted-foreground text at the smallest sizes
  (`text-[10px]`/`text-[11px]` helper copy). Recommend a contrast checker pass on those before launch —
  they are secondary metadata, but worth confirming ≥ 4.5:1 (or 3:1 as large/again-secondary).

## Motion

`framer-motion` animations are gated by `useReducedMotion()` on the homepage and Document Workspace, so
users with `prefers-reduced-motion` get static layouts. Streaming caret uses `animate-pulse` (subtle,
non-vestibular).

## Honest limitations

- No automated axe-core scan, no NVDA/VoiceOver run, no programmatic contrast-ratio report were executed
  in this environment. Findings are from reading the source, which shows a consistently
  accessibility-aware component library.
- Recommended pre-launch: one axe-core pass per route + a screen-reader smoke test of the chat send →
  answer → citations → read-aloud flow.

## Net

Accessibility posture is strong and intentional in the source (labels, roles, semantics, focus-visible,
reduced-motion, non-colour-only status). The one concrete gap found — touch-unreachable hover controls —
was fixed this pass.

---

## V2 addendum (design-elevation pass) — 2026-07-25

The V2 visual elevation was authored to be accessible by construction:

- **Decorative motion is invisible to assistive tech.** The hero aurora + floating blobs are
  `aria-hidden` and `pointer-events-none` — they never enter the accessibility tree, never receive focus,
  and never intercept input.
- **Reduced motion still wins.** The aurora and blobs are ordinary CSS `animation`s, so the pre-existing
  `prefers-reduced-motion` rule freezes them to a static frame automatically. Framer entrances also honour
  `useReducedMotion()`. No new always-on motion was introduced.
- **Focus is more visible, not less.** The composer's new `.s4f-focus-glow` adds a brand ring on
  `:focus-within`, strengthening (not replacing) the global `:focus-visible` outline. Keyboard users get
  a clearer focus state on the primary input.
- **Contrast preserved via tokens.** Every new utility (glass, elevation, aurora) is authored against the
  existing light/dark HSL tokens; text still renders on `--card`/`--foreground` pairs, and glass surfaces
  keep `hsl(var(--card)/0.72)` behind text (not a low-contrast wash). Small helper text sizes remain
  flagged (as in the base report) for a pre-launch contrast-ratio check.
- **New `UserCard`** uses semantic text (role label) with a decorative `aria-hidden` status dot — meaning
  is conveyed textually, not by the dot alone.

**Unchanged limitation:** no automated axe/screen-reader run was performed here; the pre-launch
recommendations above still stand. V2 added no new interactive control that lacks a label — the sidebar
UserCard is presentational.
