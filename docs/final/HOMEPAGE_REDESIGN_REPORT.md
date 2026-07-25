# Homepage Redesign Report — 2026-07-25

Part 1 (Hero) + Part 3 (Welcome experience). Refined, not rebuilt — the existing premium homepage
(`features/chat/WelcomeScreen.tsx`) kept its structure and gained a cinematic, motion-aware backdrop.

## Hero (Part 1)

### Before
Static radial glow (`.s4f-hero-glow`) behind a centered brand mark, greeting, gradient sub-headline,
stat pills, language switcher, and the composer/quick-start below.

### After
- **Animated aurora backdrop** (`.s4f-aurora`) — a slow 20s drift of layered brand-green/blue radials,
  replacing the static glow. Subtle, never flashy.
- **Two floating blobs** (`.s4f-blob`) — blurred brand-colour orbs drifting on a 16s loop, one offset by
  `-7s` so they never move in lockstep. Purely decorative, `aria-hidden`, `pointer-events-none`.
- **Overflow-safe:** the decorative layer is `absolute inset-0 -z-10 overflow-hidden`, clipped to the
  hero container, so the blur never causes horizontal page scroll on any viewport.
- **Reduced-motion:** the global `prefers-reduced-motion` rule freezes the aurora/blobs to a static
  premium frame — no bespoke guard needed.
- Preserved: staged Framer entrance (`rise(i)` with eased `y`/opacity), brand mark with glow, gradient
  greeting text, glass stat pills, animated language pill (`layoutId="lang-active"` spring).

## Welcome experience (Part 3)

The two-mode hub is preserved and remains the KB-honest surface:

- **Hub mode:** verified quick-start **chips** + four feature cards (Chat, Ask-PDF, Voice, Multilingual).
- **Quick-start mode:** the 12 verified cards grouped into **Getting Started / Learning / Support**
  sections, each with an eased staggered reveal and hover lift (`whileHover={{ y: -2 }}`).

### KB fidelity carried forward (critical)
Every chip and card shown here was **live-verified** in the 2026-07-25 KB audit (see
`KNOWLEDGE_BASE_PROMPT_AUDIT.md`). The two ungroundable chips were already removed and replaced with
verified ones. **This redesign added zero prompts and removed zero verified prompts** — it is purely
visual. The homepage still advertises only questions the chatbot can answer today.

> On the requested categories (Admissions, Courses, Internships, Placements, Fees, Student Support,
> Faculty, Policies): the cards reflect **what the KB actually covers** — Admissions, Courses,
> Internships, Certifications, Assessments, Schedule, AI-for-Sustainable-Development, EV Technology,
> FAQs, Student/Trainer Support. Categories the KB does **not** cover today (e.g. Fees, Placements as
> standalone grounded topics, Faculty bios) are **not** fabricated into cards — honesty over completeness,
> per the standing mandate.

## Typography & spacing
Hero headline `text-2xl → sm:text-4xl` semibold tracking-tight; supporting line `max-w-md` muted; generous
`py-10 sm:py-16` breathing room; centered `max-w-3xl` column.

## Responsive
`px-4` gutters, `flex-wrap` chips, feature grid `grid-cols-1 sm:grid-cols-2`, quick-start grid
`grid-cols-2 sm:grid-cols-3`. No fixed widths; backdrop clipped. Validated by `next build`.

## Files
`features/chat/WelcomeScreen.tsx` (hero backdrop), `styles/globals.css` (aurora/blob utilities).
