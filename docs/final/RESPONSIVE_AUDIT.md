# Responsive Audit — 2026-07-25

Method: **code audit** of the rendered components plus a clean `next build` (which validates the CSS/JS
that ships). Physical multi-device testing was **not** performed in this environment; findings below are
from reading the actual Tailwind breakpoints and layout primitives in the source, and one concrete
defect was found and fixed.

## Breakpoint strategy (Tailwind defaults)

`sm 640 · md 768 · lg 1024`. The app is mobile-first: base classes target the smallest viewport, with
`sm:`/`md:`/`lg:` progressively enhancing.

## Per-surface findings

| Surface | Responsive behaviour (from source) | Status |
|---|---|---|
| Homepage `WelcomeScreen` | `mx-auto w-full max-w-3xl px-4 py-10 sm:py-16`; features `grid-cols-1 sm:grid-cols-2`; quick-start `grid-cols-2 sm:grid-cols-3`; chips `flex-wrap`. | ✅ scales |
| Chat `ChatView` | `mx-auto max-w-3xl px-4`; scroll container `min-h-0 flex-1 overflow-y-auto`; column flex `h-full min-h-0 flex-col`. | ✅ no body overflow |
| Message bubbles | User `max-w-[85%]`, assistant `min-w-0 flex-1` with `truncate` on titles; `dir="auto"` for script direction. | ✅ |
| **Message actions** | Were hover-only (`opacity-0 group-hover`) → invisible/unreachable on touch. **Fixed:** visible on mobile, hover-reveal `sm:` and up. | ✅ **fixed** |
| Composer | `mx-auto max-w-3xl`; textarea auto-resizes `max-h-[200px]`; buttons `shrink-0`. | ✅ |
| Sidebar | `hidden … md:flex w-72` — hidden below `md`, so no cramped sidebar on mobile; chat list `overflow-y-auto`. | ✅ |
| Document Workspace (modal) | Overlay `p-2 sm:p-6`; panel `max-h-[92vh] max-w-6xl`; body `grid-cols-1 md:grid-cols-[260px_1fr]` — stacks on mobile, splits on desktop; delete button touch-fix applied. | ✅ |
| My Learning | `mx-auto max-w-5xl px-4`; card grids `grid gap-3 sm:grid-cols-2`. | ✅ |
| Analytics | `max-w-6xl`; metric grids `sm:grid-cols-2 lg:grid-cols-*`; tables wrapped. See note below. | ✅ (see tables) |

## Overflow / clipping checks

- **Horizontal body scroll:** every primary container uses `w-full`/`max-w-*` + `px-*`; no fixed pixel
  widths on top-level content. Wide content (chat scroll, modal body, doc list) is inside
  `overflow-y-auto`/`overflow-hidden` regions.
- **Cards:** quick-start cards use `min-w-0` + `truncate`/`leading-snug` so long titles wrap or ellipsize
  rather than push the grid wide.
- **Tables (Analytics):** rendered inside bordered card sections; recommend confirming any future wide
  metric table sits in an `overflow-x-auto` wrapper on very narrow screens (current tables are 2-column
  key/value and fit). Logged as a low-priority watch item, not a current defect.

## Defect found & fixed

**Touch-hidden controls** (chat message actions + document delete): hover-gated affordances are a
genuine mobile/tablet accessibility+responsive defect. Fixed by making them visible without hover on
`< sm` viewports while preserving the clean desktop hover-reveal. See `UX_IMPROVEMENTS_REPORT.md`.

## Honest limitations

- No device lab / emulator matrix was run here. Claims above are derived from the source breakpoints and
  a successful production build, not from pixel inspection on real Desktop/Laptop/Tablet/Mobile hardware.
- Recommended pre-launch: a quick manual pass at 360px, 768px, 1024px, 1440px in browser devtools once
  the client is redeployed — the code is structured to pass, but visual confirmation is cheap and worth
  doing.
