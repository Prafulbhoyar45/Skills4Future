# Visual Consistency — Final — 2026-07-25

Part 7. Final consistency verification across all pages before v1.0.0.

## Consistency matrix

| Dimension | Source of truth | Consistent? |
|---|---|---|
| Colour tokens | `hsl(var(--…))` (light + dark) in `globals.css` | ✅ |
| Typography | one scale + `--font-sans/mono` | ✅ |
| Border radius | `--radius` 16px + conventions (`rounded-2xl/xl/full`) | ✅ |
| Elevation / shadows | `.s4f-elevate-sm/md/lg` + base `shadow-sm` | ✅ |
| Icon sizing | Lucide only; `size-3…6` by context | ✅ |
| Interaction timing | 150ms buttons, **180ms** lift (V4), 340ms one-shot entrances | ✅ |
| Loading pattern | **skeletons on data pages** (V4) + inline spinners for in-action progress | ✅ (unified V4) |

## Loading-pattern consistency (tightened in V4)
Before V4, loading was mixed: some surfaces used skeletons, the two data dashboards used a bare spinner.
Now the rule is uniform and intentional:
- **Full-surface data load** (Analytics, My Learning, route-level `loading.tsx`) → **skeleton** matching
  the final layout.
- **In-action progress** (Ask-PDF "Uploading & indexing…", "Thinking…", button `loading`) → **inline
  spinner** — correct, because the surrounding layout is already present.

This distinction (skeleton for first paint, spinner for in-place action) is a deliberate, consistent
system — not an inconsistency.

## Timing consistency (Part 8)
`.s4f-lift` reduced 240ms → **180ms**, bringing every hover/press micro-interaction under the 200ms bar.
Button interactions are 150ms. Entrance reveals (340ms, one-shot, `animate-fade-in-up`) are classified as
**reveals**, not micro-interaction transitions, and are frozen under reduced-motion — documented as
intentional rather than in violation.

## Per-page spot check

| Page | Radius | Elevation | Icons | Timing | Verdict |
|---|---|---|---|---|---|
| Homepage | ✅ rounded-2xl cards | ✅ glass + lift | ✅ Lucide | ✅ | consistent |
| Chat | ✅ | ✅ | ✅ | ✅ | consistent |
| Ask-PDF | ✅ | ✅ | ✅ | ✅ | consistent |
| Analytics | ✅ | ✅ glass cards | ✅ | ✅ + skeleton | consistent |
| My Learning | ✅ | ✅ | ✅ | ✅ + skeleton | consistent |
| Sidebar / Nav | ✅ | ✅ elevate-sm | ✅ | ✅ | consistent |
| Login | ✅ | ✅ | ✅ | ✅ | consistent |

## Residual (honest)
A few feature components still hand-roll an inline `Loader2` for **in-action** progress (e.g. document
upload). This is the *correct* pattern for that case (layout already present) and is visually identical to
the Button spinner — **not** an inconsistency. No remaining visual inconsistency requiring a fix was found.
