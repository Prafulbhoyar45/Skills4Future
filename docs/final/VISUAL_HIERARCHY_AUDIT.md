# Visual Hierarchy Audit — 2026-07-25

Part 1 + Part 15. A page-by-page read of the shipped UI for spacing rhythm, type hierarchy, section
separation, and clarity of primary/secondary action + current state. Method: source review of each
route/feature component. Findings are stated honestly, including where the app was already correct.

## Type & spacing scale (the reference the audit measures against)

- **Type:** page title `text-xl/2xl → sm:text-4xl` semibold tracking-tight · section label
  `text-xs font-semibold uppercase tracking-wider text-muted-foreground` · body `text-[15px] leading-7` ·
  meta `text-[11px]`.
- **Spacing:** page gutter `px-4`; section gap `space-y-5/6`; card padding `p-3/p-4`; column widths
  `max-w-3xl` (chat/hero), `max-w-5xl` (My Learning), `max-w-6xl` (Analytics/Docs).
- **Radius/elevation:** `--radius` 16px; `.s4f-elevate-sm/md/lg`.

## Page-by-page

| Page | Hierarchy | Primary action | State clarity | Verdict |
|---|---|---|---|---|
| **Homepage** | Brand mark → greeting → sub-line → composer; feature cards secondary | Composer (largest, centered) | Stat pills show conversations/answers; language pill `aria-pressed` | ✅ clear |
| **Chat** | Answer content leads; source badge + citations + actions descend in weight | Composer (sticky bottom, glass) | Source badge (KB vs General AI), confidence indicator, streaming caret | ✅ clear |
| **Ask-PDF (Doc Workspace)** | Upload zone → doc list → chat; quick-actions grouped | Upload dropzone / Send | Status chips (needs OCR), selected state, "Thinking…" | ✅ clear |
| **Analytics** | Section headers → metric cards → tables | (read-only dashboard) | Honest "No data available yet." + notes | ✅ clear |
| **My Learning** | Header → sectioned cards (courses/progress/…) | (read-only) | Progress bars, submission status, honest empty state | ✅ clear |
| **Sidebar** | New chat (primary) → search → recent list → UserCard/KB status | "New chat" (filled button, top) | KB "Version · Active" pulse; UserCard active-session dot | ✅ clear |
| **Login** | Brand → form → submit | Sign-in button | Field validation, disabled/loading | ✅ clear |

## Primary vs secondary action rule (verified)

- **Primary** = filled `Button` (default variant, brand green) — one per view (New chat, Send, Sign in,
  Upload).
- **Secondary** = `outline`/`ghost`/`secondary` variants (All features, Cancel, Retry, quick-actions).
- **Tertiary/meta** = ghost icon buttons (copy, read-aloud, feedback) at reduced opacity until
  hover/focus (and now always visible on touch).

This mapping is consistent across pages — no view presents two competing filled primaries.

## Whitespace & density

Content columns are `max-w-*`-capped and centered, so line length stays readable on ultra-wide displays;
cards use uniform `p-3/p-4`; sections separated by `space-y-5/6` and, on the homepage quick-start, a
gradient hairline divider (`h-px bg-gradient-to-r from-border to-transparent`).

## Fixes applied this pass (hierarchy-adjacent)

- **Focus hierarchy** made consistent (Input/Textarea now share the exact focus ring) so the "which field
  is active" signal is identical everywhere — see `DESIGN_SYSTEM_CONSISTENCY.md`.
- **Button state hierarchy** unified (hover/focus/pressed/disabled/loading) so action affordances read the
  same across every screen.

## Honest note
No hierarchy defects requiring layout surgery were found — prior passes had already established a sound
rhythm. V3's contribution to hierarchy is **consistency of interactive-state signalling**, not
re-layout.
