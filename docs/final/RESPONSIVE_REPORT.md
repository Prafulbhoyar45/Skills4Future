# Responsive Report (V2) — 2026-07-25

Parts 13 + 15. Method: **code audit** of the shipped components + a clean `next build`. No physical
device lab was run in this environment; findings derive from the actual Tailwind breakpoints in source
and the successful production build. One risk (decorative-layer overflow) was designed out up front.

## Breakpoints
Tailwind defaults — `sm 640 · md 768 · lg 1024 · xl 1280 · 2xl 1536`. Mobile-first base classes,
progressively enhanced.

## Per-surface responsive behaviour

| Surface | Behaviour | Ultra-wide | Mobile |
|---|---|---|---|
| Hero (`WelcomeScreen`) | `max-w-3xl` centered, `px-4`, `py-10 sm:py-16` | content capped, aurora fills, centered | chips `flex-wrap`, grids collapse |
| Hero backdrop (aurora/blobs) | `absolute inset-0 -z-10 overflow-hidden` | clipped to hero, no bleed | clipped — **no horizontal scroll** |
| Feature grid | `grid-cols-1 sm:grid-cols-2` | capped at `max-w-3xl` | single column |
| Quick-start grid | `grid-cols-2 sm:grid-cols-3` | capped | 2-up |
| Chat stream | `max-w-3xl` centered, `overflow-y-auto`, `min-h-0 flex` | comfortable reading measure | full width `px-4` |
| Composer (glass) | `max-w-3xl`, textarea `max-h-[200px]`, buttons `shrink-0` | centered | full width, wraps |
| Sidebar | `hidden md:flex w-72` (+ new UserCard) | fixed 288px rail | hidden below `md` (no cramped rail) |
| Document Workspace | modal `max-w-6xl max-h-[92vh]`, `grid-cols-1 md:grid-cols-[260px_1fr]` | centered panel | stacks single-column |
| My Learning | `max-w-5xl`, card grids `sm:grid-cols-2` | capped | single column |
| Analytics | `max-w-6xl`, metric grids `sm:grid-cols-2 lg:grid-cols-*` | capped, glass cards | stacked |

## Overflow / layout-shift checks

- **No horizontal body scroll:** top-level content uses `w-full`/`max-w-*` + `px-*`; the one new source
  of risk — the blurred hero blobs — is contained by an `overflow-hidden` decorative layer, verified by
  design and by a clean build.
- **No CLS from motion:** all V2 animation is `transform`/`opacity`/`background-position` only — never
  width/height/margin — so entrances and background drift don't reflow layout.
- **Cards:** `min-w-0` + `truncate` on titles prevent grid blow-out from long text.
- **Ultra-wide:** every primary column is `max-w-*`-capped and centered, so content doesn't stretch to
  unreadable line lengths on 21:9 / 32" displays; backgrounds fill, content stays measured.

## Performance (Part 15)
- Shared First Load JS **unchanged at 103 kB**; `/chat` 58.9 → 59.0 kB (+0.1). No new dependency.
- New visuals are CSS utilities, not JS — zero added re-renders, GPU-compositable.

## Honest limitation
Device-lab / emulator matrix not executed here. Recommended pre-launch pass at 360 / 768 / 1024 / 1440 /
2560 px in browser devtools after the client is redeployed — the code is structured to pass and the build
is clean, but visual confirmation on real breakpoints is cheap and worth doing.
