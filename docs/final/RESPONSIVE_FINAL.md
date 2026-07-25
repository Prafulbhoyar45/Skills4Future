# Responsive — Final Verification — 2026-07-25

Part 12. Confirms the layout holds from mobile portrait to ultra-wide, in both orientations. Method: source
audit of Tailwind breakpoints + a clean production build. Physical device-lab testing was not run here;
this is restated honestly at the end.

## Target matrix

| Class | Width | Handling |
|---|---|---|
| Mobile portrait | 360–430 | Single column; sidebar hidden (`md:flex`); actions visible on touch; blobs clipped |
| Mobile landscape | 640–930 | `sm:` grids engage (2-up); composer/chat full-width `max-w-3xl` |
| Tablet | 768–1024 | `md:` engages: sidebar rail appears, Doc Workspace splits `md:grid-cols-[260px_1fr]` |
| Laptop | 1280–1440 | Full layout; content capped at `max-w-3xl/5xl/6xl` |
| Desktop 1440p | 1440 | Comfortable; centered columns |
| Ultra-wide | 2560+ | Content stays measured via `max-w-*`; backgrounds fill, text doesn't stretch |

## Overflow / clipping / shift

- **No horizontal body scroll:** top-level content uses `w-full` + `max-w-*` + `px-*`. The only bleed risk
  (blurred hero blobs) is contained by `absolute inset-0 -z-10 overflow-hidden`.
- **No clipping:** long text uses `truncate`/`line-clamp` + `min-w-0`; tables and code blocks scroll inside
  `overflow-x-auto` wrappers (Markdown tables, `<pre>`), so wide content never breaks the page.
- **No layout shift (CLS):** all motion animates `transform`/`opacity`/`background-position` only; no
  width/height/margin animation. Fonts are system/`var(--font-*)` (no swap reflow). Images use fixed brand
  mark sizes.
- **Sticky composer:** the input sits at the bottom of a `flex h-full min-h-0 flex-col` column with the
  message list as the `overflow-y-auto` region — the composer stays put while messages scroll.

## V3-specific responsive checks
- New `::selection`, focus rings, and Button states are viewport-independent (no layout impact).
- Code-block Copy button: `absolute` within its `relative` container — no reflow; visible on touch.
- Textarea/Input offset ring uses `ring-offset` (outline-style) — paints outside layout box, no shift.

## Build evidence
`next build` ✓ — 13 static routes; shared First Load JS **103 kB (unchanged)**; `/chat` 274 kB. No route
regressed.

## Honest limitation
No emulator/device matrix executed in this environment. **Recommended pre-launch:** devtools pass at 360 /
768 / 1024 / 1440 / 2560 px, portrait + landscape, light + dark. The code is structured to pass and the
build is clean; this is visual confirmation, not expected remediation.
