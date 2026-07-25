# Performance UI Report — 2026-07-25

Part 13. Confirms the V3 polish did not cost bundle size, rendering, or animation performance.

## Bundle (from `next build`)

| Route | First Load JS | Δ vs pre-V3 |
|---|---|---|
| `/` | 188 kB | 0 |
| `/chat` | 274 kB | +1 kB |
| `/analytics` | 219 kB | 0 |
| `/my-learning` | 217 kB | 0 |
| **Shared by all** | **103 kB** | **0** |

- **No new dependency** was added. `Loader2` (Button loading) comes from `lucide-react`, already bundled;
  the `/chat` +1 kB is rounding from the Markdown/Button touch-points, not a new import.
- CSS additions (`::selection`, focus offsets, elevation/glass/aurora from V2) are utility classes — they
  add negligible bytes and **zero JS**.

## Rendering

- No new React state, effects, context, or providers were introduced in V3. All changes are className/CSS
  or an optional prop on an existing primitive.
- `Markdown` remains `React.memo`'d; the Button change adds one conditional node only when `loading` is
  true.
- No new re-render sources: no new stores, no new subscriptions, no inline object/array props added to hot
  lists.

## Animation

- All motion is **compositor-friendly** (`transform`/`opacity`/`background-position`); no animation of
  layout properties → no layout thrashing, no forced reflow.
- Interaction transitions are **150ms**; ambient background is slow and GPU-composited; everything is
  frozen under `prefers-reduced-motion`.
- Decorative layers are `pointer-events-none` — no hit-testing cost, no input latency.

## Layout thrashing / reflow
- No JS reads layout then writes style in a loop. Auto-resize textarea sets height in a single
  `useLayoutEffect` keyed to value (existing behaviour, unchanged).
- `ring-offset` focus rings paint outside the layout box (outline semantics) — no reflow on focus.

## Verdict
Performance budget **held**: bundle flat (103 kB shared), no new deps, no new re-renders, GPU-only
animation. World-class feel achieved through CSS and shared-primitive consistency, not heavier JS.
