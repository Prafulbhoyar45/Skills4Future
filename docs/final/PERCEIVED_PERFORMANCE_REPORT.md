# Perceived Performance Report — 2026-07-25

Part 3. The V4 focus area: making loading feel fast and intentional without touching real performance.

## The defect (before V4)
Analytics and My Learning fetched their data and, while `loading`, rendered a single centered spinner
(`Loader2` + "Loading…"). On any non-trivial latency this reads as: blank-ish screen → spinner → **abrupt
snap** to a dense, fully-populated dashboard. That snap is the "flash content" the brief calls out and is
the biggest perceived-slowness moment in the app.

## The fix
Replaced both spinners with **layout-matching skeletons** built from the existing `Skeleton` primitive:

| Page | Skeleton mirrors |
|---|---|
| Analytics | section label + 7-tile metric grid (`grid-cols-2 sm:grid-cols-3 lg:grid-cols-4`) + two section cards |
| My Learning | three sectioned cards, each with a 2-up card grid |

When data resolves, the real content mounts with `animate-fade-in` (opacity-only, one-shot) **in the same
layout position** — so the transition is a soft fade from placeholder to content, with no layout jump and
no flash. This is the standard "skeleton → progressive render" pattern (Linear/Vercel-class).

## Why this improves *perceived* performance
- The user sees the **shape** of the result immediately, so the wait feels shorter (well-documented
  perception effect) even though actual fetch time is identical.
- No content jump = no re-orientation cost when data lands.
- The skeleton pulse signals "working", replacing an ambiguous spinner with a preview of the real layout.

## Real performance impact: none
- **No new dependency**; reuses `Skeleton` (`animate-pulse` CSS).
- **Bundle:** shared First Load JS **unchanged at 103 kB**; `/analytics` +0.12 kB, `/my-learning` +0.08 kB
  (skeleton markup only).
- **No new fetch, no new state, no new re-render source** — the skeleton renders during the same existing
  `loading` boolean; it adds zero network or compute.
- **Animation cost:** `animate-pulse` is opacity-only (compositor), and frozen under reduced-motion.

## Other loading surfaces (audited, already correct)
- **In-action progress** (Ask-PDF "Uploading & indexing…", "Thinking…", Button `loading`) correctly uses
  inline spinners — the surrounding layout is already present, so a skeleton would be wrong there.
- **Route-level** `app/loading.tsx` uses a full-page spinner for the initial shell — acceptable (pre-shell,
  nothing to skeleton yet).
- **Chat** already uses optimistic UI (user message renders instantly) + typing state + token streaming —
  no change needed.

## Timing
`.s4f-lift` hover transition tightened 240ms → 180ms so all micro-interactions sit under 200ms.

## Verdict
Perceived performance improved on the two heaviest pages with **zero** real-performance cost. Release-ready.
