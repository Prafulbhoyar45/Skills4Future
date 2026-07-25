# Safe-Area Support Report — 2026-07-25

Part 5 + Part 14. How the app respects device insets (notch / Dynamic Island / gesture bar) and its PWA
readiness.

## The prerequisite (was missing, now fixed)
`env(safe-area-inset-*)` only resolves when the page opts in with `viewport-fit=cover`. There was **no
viewport meta at all**. Added in `app/layout.tsx`:

```
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",        // <-- enables env(safe-area-inset-*)
  themeColor: [ light #ffffff, dark #0f1a13 ],
};
```
Zoom is intentionally NOT disabled (no `maximumScale`) — pinch-zoom stays available for accessibility.

## Inset utilities (styles/globals.css)
`env()` returns 0 on devices without insets, so these are no-ops off-notch:
- `pt-safe` / `pb-safe` / `pl-safe` / `pr-safe` / `px-safe` — raw insets.
- `pt-safe-2`, `pb-safe-3`, `pb-safe-4` — **base padding + inset** (content keeps its own gap AND clears
  the inset): e.g. `padding-bottom: calc(1rem + env(safe-area-inset-bottom))`.

## Where insets are applied
| Surface | Inset | Why |
|---|---|---|
| Header (`Header.tsx`) | `pt-safe` | clears status bar / notch at the top |
| Chat composer (`MessageComposer.tsx`) | `pb-safe-4` | input sits above the home indicator |
| Mobile drawer (`Sidebar.tsx`) | `pt-safe pb-safe pl-safe` | drawer content clears top/bottom/left insets |
| Landing header/footer (`app/page.tsx`) | `pt-safe-2` / `pb-safe-4` | public page respects insets |
| Landing container | `px-safe` | landscape left/right notch |

## Dynamic viewport height
`h-dvh` / `min-h-dvh` replace `h-screen`/`min-h-screen` on the shell, body, login and landing — so the
sticky composer doesn't get pushed under the mobile browser chrome when the URL bar shows/hides.

## PWA readiness (Part 14)
| Item | Status |
|---|---|
| Manifest | ✅ `app/manifest.ts` → `/manifest.webmanifest` (200): name, short_name, theme_color `#7AC70C`, background_color, `display: standalone`, orientation `portrait`, icons |
| Theme color | ✅ light/dark `theme-color` meta (adaptive) |
| Apple mobile web app | ✅ `appleWebApp` (capable, title, status-bar style) |
| Viewport | ✅ `viewport-fit=cover`, device-width |
| Icon | ✅ `/icon.svg` (scalable brand mark) served 200 |
| **PNG / maskable / apple-touch-icon** | ⚠️ **pending design assets** — a scalable SVG covers the manifest + favicon; iOS home-screen and Android maskable icons want dedicated PNGs (192/512 + maskable) and an `apple-touch-icon.png`. Generating production-quality binary icons requires design files and is a documented pre-launch asset task. |
| Splash screen | ⚠️ derives from manifest `background_color` + icon on Android; bespoke iOS splash images need the PNG assets above. |
| Offline page | ➖ not implemented (no service worker) — out of scope for this pass; the app is online-first. |

## Verification
`/manifest.webmanifest` → 200, `/icon.svg` → 200, `<meta viewport>` contains `viewport-fit=cover`,
`<meta name="theme-color">` present — all confirmed by executed Playwright/curl checks.

## Honest note
Exact pixel inset behaviour (e.g. iPhone 15 Dynamic Island, Android 3-button vs gesture nav) is best
confirmed on physical hardware; the app uses the standard, correct CSS mechanisms and opts in via
`viewport-fit=cover`, which is the required foundation.
