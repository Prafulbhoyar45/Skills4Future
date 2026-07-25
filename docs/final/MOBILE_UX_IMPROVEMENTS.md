# Mobile UX Improvements — 2026-07-25

Every change made in this mobile pass, with the file and the reason. Refine-not-redesign: no feature
added, no backend/AI/business-logic touched. 11 files.

## Navigation — the headline fix
**`components/layout/Sidebar.tsx`** + **`components/layout/AppShell.tsx`**
- Before: sidebar was `hidden md:flex` — invisible on phones; the header Menu button toggled a state that
  rendered nothing. Mobile users had **no way to reach** New Chat, chat history, My Learning, Analytics,
  Administration, Settings, or the account/KB cards.
- After: on `< md` the sidebar is an **overlay drawer** — `fixed inset-y-0 left-0 z-50 w-[86vw] max-w-xs`,
  a tap-to-close backdrop (`z-40`), slide-in animation, and safe-area padding. On `md+` it stays the
  inline `w-72` rail (desktop unchanged).
- Drawer **starts closed on mobile** (AppShell mount effect closes it below `md`, so it never covers the
  page on load) and **auto-closes** after tapping New Chat, a chat, or a nav link.

## Safe area (notch / Dynamic Island / home indicator)
- **`app/layout.tsx`** — added a `viewport` export with `viewport-fit: cover` (the prerequisite for
  `env(safe-area-inset-*)` to resolve) + theme-color; `appleWebApp` metadata.
- **`styles/globals.css`** — safe-area utilities (`pt-safe`, `pb-safe`, `pl-safe`, `pr-safe`, `px-safe`,
  `pb-safe-3/4`, `pt-safe-2`) + `h-dvh`/`min-h-dvh`.
- **`Header.tsx`** — `pt-safe` (clears the status bar / notch).
- **`MessageComposer.tsx`** — `pb-safe-4` (input clears the home indicator).
- **`Sidebar.tsx`** drawer — `pb-safe pl-safe pt-safe`.
- **`app/page.tsx`** landing — `pt-safe-2` header, `pb-safe-4` footer, `px-safe` container.

## Viewport height (mobile URL-bar jump)
- **`AppShell.tsx`** `h-screen` → `h-dvh`; **`layout.tsx`** body `min-h-screen` → `min-h-dvh`;
  **`LoginForm.tsx`** and **`app/page.tsx`** `min-h-screen` → `min-h-dvh`. The sticky composer no longer
  jumps when the mobile browser chrome shows/hides.

## Touch targets (≥44×44)
- **`app/page.tsx`** — landing "Sign in" `size="sm"` (61×32) → `h-11 rounded-xl px-4` (**76×44**).
- **`MessageComposer.tsx`** — Send/Stop `size-9` (36×36) → `size-11 sm:size-9` (**44×44** on mobile,
  compact on desktop).

## Accessibility
- **`Sidebar.tsx`** — fixed a **duplicate `nav[aria-label="Primary"]`** landmark (the inner role-aware nav
  is now `"Pages"`), so screen readers see one Primary navigation.
- Nav links padding bumped `py-1.5` → `py-2` for easier tapping.
- **Zoom preserved** — `viewport` intentionally omits `maximum-scale`, so pinch-zoom stays enabled
  (never disable zoom).

## PWA readiness (Part 14)
- **`app/manifest.ts`** (new) — name/short_name/theme_color/background_color/`display: standalone`/
  orientation/icons → served at `/manifest.webmanifest`.
- **`public/icon.svg`** (new) — brand gradient mark (scales to any size).
- Honest gap: dedicated PNG / maskable / apple-touch-icon assets + splash images need design files; see
  `SAFE_AREA_SUPPORT_REPORT.md`.

## Hardening
- **`AnalyticsDashboard.tsx`** — `overflow-x-hidden` on the root so a transient chart-layout frame can
  never produce page-level horizontal scroll on the densest page.

## Verification
All changes verified by executed Playwright runs (0 overflow at 7 widths; drawer open/close; touch
sizes; meta present) + `tsc`/ESLint/vitest/`next build`. Details in the other mobile reports.
