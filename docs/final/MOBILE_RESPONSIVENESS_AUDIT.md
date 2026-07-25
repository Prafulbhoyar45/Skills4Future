# Mobile Responsiveness Audit — 2026-07-25

Executed audit: a real browser (Playwright/Chromium) driven at every supported width (320/360/375/390/
412/430/480 px), logged out and logged in, measuring horizontal overflow and touch-target sizes. Nothing
here is assumed. Frontend-only; no backend/AI/business-logic change.

## Method
- `document.documentElement.scrollWidth − window.innerWidth` per page/width (>1px = horizontal scroll).
- Bounding-box measurement of interactive controls (<44px flagged).
- Functional drawer test (open via menu, close via backdrop + on nav).
- Authenticated pages reached via a real UI login (the protected-route hard-nav hydration race otherwise
  redirects a direct `goto` to `/login` — an important testing detail, not a product bug).

## Findings & fixes

| # | Finding | Severity | Fix | Verified |
|---|---|---|---|---|
| 1 | **No mobile navigation** — sidebar was `hidden md:flex`; the header Menu button did nothing below `md`. New Chat, history, My Learning, Analytics, Settings, user card were all unreachable on a phone. | High | Sidebar rebuilt as an **overlay drawer** on mobile (fixed, slide-in, backdrop, auto-close on nav); inline on desktop. | drawer opens (320px) + closes via backdrop/nav |
| 2 | **No viewport meta** → `viewport-fit=cover` absent, so `env(safe-area-inset-*)` could never resolve. | High | Added Next `viewport` export (`viewport-fit: cover`, `width=device-width`, theme-color; zoom left ENABLED). | `<meta viewport>` contains `viewport-fit=cover` |
| 3 | **No safe-area support** — notch/home-indicator would overlap the header/composer/drawer. | High | Safe-area utilities applied to header (top), composer (bottom), drawer (all sides), landing header/footer. | drawer has `pb-safe`; composer `pb-safe-4` |
| 4 | **No PWA manifest / theme-color / apple meta** (Part 14). | Med | `app/manifest.ts` + `public/icon.svg` + `appleWebApp` metadata + theme-color. | `/manifest.webmanifest` 200, `/icon.svg` 200 |
| 5 | **`h-screen`/`min-h-screen`** → mobile URL-bar 100vh jump could push the sticky composer off-screen. | Med | Shell/pages use **`h-dvh`/`min-h-dvh`** (dynamic viewport height). | shell renders, composer sticky, no jump |
| 6 | **Touch targets < 44px** — landing "Sign in" 61×32; composer Send 36×36. | Med | Sign in → **76×44**; composer Send/Stop → **44×44** on mobile (`size-11 sm:size-9`). | measured 76×44 and 44×44 |
| 7 | **Duplicate `nav[aria-label="Primary"]`** landmark (sidebar + inner nav). | Low (a11y) | Inner nav relabelled `"Pages"`. | exactly 1 "Primary" landmark |
| 8 | Analytics could momentarily exceed width during chart layout at 320px. | Low | Defensive `overflow-x-hidden` on the analytics root (inner tables/charts keep their own `overflow-x-auto`). | 0 overflow at all widths |

## Headline result — zero horizontal overflow everywhere

| Page | 320 | 360 | 375 | 390 | 412 | 430 | 480 |
|---|---|---|---|---|---|---|---|
| /login | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| / (landing) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /chat (auth) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /my-learning (auth) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /analytics (admin) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| /forbidden (trainer→analytics) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

`SIGNOFF_MAX_OVERFLOW = 0` across the whole matrix.

## Per-page notes
- **Homepage/landing** — single column, hero scales, Sign-in tappable, safe-area header/footer.
- **Login** — single column below `lg` (brand panel `hidden lg:flex`), `min-h-dvh`, inputs full-width.
- **Chat** — sticky glass composer with bottom safe-area; Send/Stop 44px; drawer for nav.
- **Ask-PDF** — modal is `p-2 sm:p-6` + `max-h-[92vh]`, `grid-cols-1 md:grid-cols-[260px_1fr]` (stacks on mobile); touch-reachable delete (prior pass).
- **Analytics** — admin-only (trainer → /forbidden via RBAC); metric grids `grid-cols-2 sm:grid-cols-3 lg:grid-cols-4`; overflow-hardened.
- **My Learning** — sectioned cards `sm:grid-cols-2`; skeleton loader; honest empty state.
- **Sidebar/drawer** — overlay with backdrop; user card; scrolls; safe-area.

## Gates
`tsc` clean · ESLint 0 · vitest 15/15 · `next build` ✓ (shared 103 kB, `/manifest.webmanifest` route).

See companion reports for breakpoints, safe-area, touch, performance, and the signoff.
