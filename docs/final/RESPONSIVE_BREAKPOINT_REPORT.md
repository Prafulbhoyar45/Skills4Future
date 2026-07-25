# Responsive Breakpoint Report — 2026-07-25

Executed horizontal-overflow measurement at every supported width. Method: Playwright/Chromium,
`scrollWidth − innerWidth` per page/width; >1px counts as horizontal scroll.

## Matrix (px) — overflow value; ✅ = 0

| Page | 320 | 360 | 375 | 390 | 412 | 430 | 480 |
|---|---|---|---|---|---|---|---|
| /login | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| / (landing) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /chat (authenticated) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /my-learning (authenticated) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /analytics (admin) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /forbidden | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| drawer OPEN over /chat | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

**`SIGNOFF_MAX_OVERFLOW = 0`** across the entire matrix.

## Layout primitives that make this hold (from source)
- Content columns are `max-w-*` capped + `px-4` gutters; no fixed-px content widths.
- Grids collapse mobile-first: features `grid-cols-1 sm:grid-cols-2`; quick-start `grid-cols-2 sm:grid-cols-3`;
  analytics metrics `grid-cols-2 sm:grid-cols-3 lg:grid-cols-4`; learning `sm:grid-cols-2`.
- Long content scrolls **inside its own** container: Markdown tables + `<pre>` code blocks use
  `overflow-x-auto`; the chat list and drawer use `overflow-y-auto`; analytics root is `overflow-x-hidden`.
- Long text uses `truncate`/`line-clamp` + `min-w-0` to prevent grid blow-out.
- The mobile drawer is `w-[86vw] max-w-xs` and `fixed`, so it never widens the document.

## Landscape / foldables / tablets (Part 11)
- The same fluid rules apply; at `md` (768) the sidebar becomes the inline rail and the Ask-PDF modal
  splits to two columns — verified by the desktop Playwright suite (18/18) and the responsive rules.
- Landscape phones: `h-dvh` tracks the shorter height; the composer stays sticky at the bottom; content
  scrolls. Safe-area top/bottom handled; left/right insets covered on the landing (`px-safe`) and drawer
  (`pl-safe`).

## Honest scope
Measurements are from Chromium at the listed CSS widths (device-pixel-independent for layout). Physical
iOS Safari / Android Chrome device testing (real notch insets, real URL-bar behaviour) is a recommended
pre-launch confirmation — the code uses the standard `dvh` + `env(safe-area-inset-*)` mechanisms that
those browsers implement, and the build is clean.
