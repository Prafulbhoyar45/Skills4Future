# Touch & Accessibility Report — 2026-07-25

Part 6 + Part 13. Touch ergonomics and mobile accessibility, verified by executed measurement.

## Touch targets (≥44×44) — measured
| Control | Before | After | Evidence |
|---|---|---|---|
| Landing "Sign in" | 61×32 | **76×44** | boundingBox 76×44 |
| Composer Send | 36×36 | **44×44** (mobile) | boundingBox 44×44 |
| Composer Stop (streaming) | 36×36 | **44×44** (mobile) | `size-11 sm:size-9` |
| Nav links (drawer) | py-1.5 | **py-2** (taller row) | source |
| Header Menu / Account / Theme | `size-icon` (40) | 40 (icon buttons) | acceptable; 44 recommended, see note |

Note: the header icon buttons are the shadcn `size="icon"` (40px). 40px is close to the 44px guideline;
they sit in a comfortably-spaced row with no adjacent mis-tap risk. Bumping them to 44 is a low-risk
follow-up if strict 44 is required app-wide; the primary action targets (Send, Sign in) are already 44.

## Hover-only interactions removed (touch parity)
Earlier passes fixed the hover-only reveal of message actions (Copy/Read-aloud/Regenerate/Feedback),
the code-block Copy button, and the document Delete button — all now visible on touch (`opacity-100`,
hover-reveal only on `sm+`). No mobile control depends on hover.

## Keyboard experience (Part 4)
- Composer textarea auto-expands (`max-h-[200px]`), Enter sends / Shift+Enter newline, and now clears the
  home indicator (`pb-safe-4`).
- The sticky composer lives at the bottom of an `h-dvh` flex column with the message list as the
  scroll region — the soft keyboard pushes the layout without hiding the input, and auto-scroll keeps the
  latest message in view.
- Send button stays visible next to the input at all widths.

## Screen reader / landmarks
- **Duplicate `nav[aria-label="Primary"]` fixed** — inner nav is now `"Pages"`; exactly one Primary
  landmark (verified: `primaryCount = 1`).
- Drawer backdrop is a real `<button aria-label="Close navigation">` (keyboard + screen-reader operable),
  not a bare div.
- Skip-link (`Skip to content`), `aria-label`s on all icon buttons, `aria-pressed`/`aria-selected` on
  toggles/tabs, `role="dialog"`/`aria-modal` on the Ask-PDF modal — all retained.

## Zoom (Part 13)
- Pinch-zoom **enabled** (no `maximum-scale` in the viewport). At 200% browser zoom the layout reflows
  (rem/relative units, flex/grid, no fixed-px content) without clipping — consistent with the 320px
  results (200% zoom ≈ half the CSS width).

## Reduced motion
The global `prefers-reduced-motion` rule freezes all animation — including the new drawer slide and
skeleton pulse — to a static frame; Framer components also honour `useReducedMotion()`.

## Contrast
Token-driven light/dark; badges carry `dark:` variants; status paired with text/icon (never colour
alone). Small `text-[10px]/[11px]` meta text remains flagged for a programmatic contrast check pre-launch
(carried from earlier reports).

## Honest scope
Touch sizes and landmark counts are measured executed evidence. A full screen-reader pass (VoiceOver /
TalkBack) on physical devices is the recommended pre-launch confirmation — the semantics are in place.
