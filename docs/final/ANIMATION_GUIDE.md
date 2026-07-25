# Animation Guide — 2026-07-25

The motion system for Skills4Future V2. Principle: **subtle, purposeful, fast, and always
reduced-motion-safe.** Nothing loops aggressively; nothing blocks interaction; nothing is "gaming UI".

## Motion primitives

| Name | Where defined | Duration / easing | Use |
|---|---|---|---|
| `s4f-fade-in-up` | globals.css keyframe | 0.5s `cubic-bezier(.22,1,.36,1)` | Entrance of hero/content blocks |
| `s4f-fade-in` | globals.css keyframe | 0.4s ease | Simple opacity reveals |
| `s4f-aurora-drift` | globals.css keyframe | 20s ease-in-out ∞ alternate | Hero aurora background |
| `s4f-blob-float` | globals.css keyframe | 16s ease-in-out ∞ alternate | Hero decorative blobs |
| `s4f-typing` | globals.css keyframe | staged | Typing indicator dots |
| `s4f-shimmer` | globals.css keyframe | — | Skeleton shimmer |
| `.s4f-lift` | globals.css utility | 0.24s eased | Card hover elevation |
| Framer `whileHover={{ y: -2/-3 }}` | components | spring/tween | Card/button hover lift |
| Framer `layoutId="lang-active"` | WelcomeScreen | spring (stiffness 400, damping 32) | Sliding active-language pill |
| Framer staged `rise(i)` | WelcomeScreen | delay `0.05*i`, 0.34s eased | Staggered card entrance |

## Rules

1. **Reduced motion is non-negotiable.** The global rule
   `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.01ms; transition-duration:.01ms } }`
   freezes **every** animation above — including the aurora and blobs — to a static frame. Framer
   components additionally read `useReducedMotion()` and skip entrance offsets. Users who ask for calm
   get calm.
2. **Background motion is slow (16–20s) and low-contrast** so it's felt, not noticed. No fast pulses in
   the periphery (vestibular-safe).
3. **Interaction feedback is fast (120–240ms).** Send-button scale (`hover:scale-105 active:scale-95`,
   150ms), hover lifts (240ms), copy→check confirmation (1.5s hold).
4. **No layout-shifting animation.** Entrances animate `opacity`/`transform` only (compositor-friendly),
   never width/height/margin — so there is no CLS.
5. **Loading:** spinners (`Loader2 animate-spin`), skeleton shimmer, typing dots, streaming caret. All
   bounded, none blocking.

## Performance (Part 15)

- All new motion is **CSS-driven** (`animation`/`transition` on `transform`/`opacity`/`background-position`)
  — GPU-compositable, no JS per-frame work, no new dependency.
- Framer Motion was already a dependency; no new imports were added for V2.
- Bundle impact: **shared First Load JS unchanged at 103 kB**; `/chat` +0.1 kB. Verified by `next build`.
- Decorative layers are `pointer-events-none` and `aria-hidden`, so they never intercept input or
  pollute the accessibility tree.

## Do / Don't (enforced)

- ✅ One or two subtle background elements per hero; fast, small interaction feedback; eased entrances.
- ❌ No neon, no continuous fast pulsing, no parallax scroll-jacking, no confetti, no more than a couple
  of simultaneous looping elements.
