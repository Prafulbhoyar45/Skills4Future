# Mobile Performance Report — 2026-07-25

Part 12. Confirms the mobile pass did not regress rendering, bundle, or animation performance.

## Bundle (from `next build`)
- Shared First Load JS: **103 kB — unchanged**.
- New route `/manifest.webmanifest`: **131 B** (metadata route, negligible).
- No new dependency added. New assets: `public/icon.svg` (~0.4 kB), `app/manifest.ts` (metadata).
- All mobile changes are CSS utilities + className adjustments + one small mount effect (AppShell) and one
  `useCallback` (Sidebar) — no new stores, contexts, or data flows.

## Rendering / re-renders
- **AppShell** adds one `useEffect` (runs once on mount to close the drawer on mobile) — O(1), no loop.
- **Sidebar** adds a `closeOnMobile` `useCallback` and a backdrop button — rendered only when the sidebar
  is open. Closed state still returns `null` (no drawer/backdrop in the tree).
- No new re-render sources in hot paths (chat stream, message list) — those files were not touched for
  layout beyond the composer's padding/size classes.

## Animation (60fps / no jank)
- Drawer slide uses Framer `x`/`opacity` (compositor-friendly transform+opacity) over 0.2s — GPU
  composited, no layout animation.
- The backdrop is `backdrop-blur-sm` (cheap) and `pointer-events` are correct (backdrop closes, drawer
  captures).
- All motion is frozen under `prefers-reduced-motion`.

## Layout shift (CLS)
- `h-dvh`/`min-h-dvh` avoid the mobile URL-bar 100vh reflow that would otherwise shift the composer.
- Safe-area padding uses `env()` (resolved at layout, static) — no runtime shift.
- Analytics `overflow-x-hidden` prevents transient horizontal jitter during chart layout.
- No content-injecting animation; entrances are opacity/transform only.

## Scrolling
- Single scroll region per surface (`overflow-y-auto` on the chat list, drawer, page bodies); momentum
  scrolling is native. Premium thin scrollbars from the base theme.
- The mobile drawer body scrolls independently; the backdrop prevents background scroll bleed by covering
  the viewport.

## Gates
`tsc` clean · ESLint 0 · vitest 15/15 · `next build` ✓ (103 kB shared). No regression versus pre-mobile
state.

## Verdict
Mobile responsiveness achieved through CSS + a minimal drawer, at **zero** bundle cost and no new runtime
work in hot paths. Performance budget held.
