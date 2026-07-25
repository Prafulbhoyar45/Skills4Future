# Chat UI — Validation Report

**Date:** 2026-07-25. Validates the homepage + starter-card + voice UI against the requirements. All checks executed headlessly against the running dev server with a real login.

## Functional
| Check | Result |
|---|---|
| Homepage shows exactly the 4 real feature cards | ✅ Skills4Future Chat · Ask a PDF · Voice Chat · Multilingual |
| "Skills4Future Chat" opens 12 Quick-Start cards | ✅ 12/12 |
| Every starter card sends the correct prompt | ✅ (e.g. "About Skills4Future" → "Tell me about Skills4Future.") |
| Prompt returns a grounded Skills4Future answer | ✅ Knowledge Base source badge + citations |
| Cards disappear after chatting; reappear on new conversation | ✅ |
| "All features" back link returns to hub | ✅ |
| Ask-PDF card opens the Document Workspace | ✅ (prior phase, unchanged) |
| Voice Chat card starts the mic dock | ✅ |
| Multilingual card focuses the EN/HI/GU switch | ✅ |
| Voice still works after opening/using starter cards | ✅ mic dock is mounted in the composer area, present throughout |

## Quality gates
| Gate | Result |
|---|---|
| `tsc --noEmit` | ✅ clean |
| `vitest` (voice mapping) | ✅ 2/2 |
| Console errors (full flow incl. a real answer) | ✅ **0** |
| Console warnings | ✅ **0** |
| Page errors / crashes | ✅ **0** |

## UX / accessibility
- **Glass cards** with hover lift and gradient sheen; **responsive** grid (2-col mobile → 3-col desktop for starters; 2-col for features).
- **Dark + light** via the existing HSL token system; `prefers-reduced-motion` disables entrance/wave animations.
- **Keyboard accessible** — every card and control is a native `<button>` with `aria-label`/`aria-pressed` and a `focus-visible` ring; the language pills use `aria-pressed`; the voice panel is `role="status" aria-live="polite"`.
- **No visual clutter** — the composer remains the primary focus; cards are secondary; nothing marked "Soon"; no placeholders.

## Notes
The single real chat performed during validation used the current generation model via the provider-failover chain and returned a grounded, cited Knowledge-Base answer — confirming the starter-card path exercises the real pipeline end-to-end, not a simulation.
