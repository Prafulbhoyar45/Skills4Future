# Final Frontend Validation — 2026-07-25

The single source of truth for "does every displayed prompt work, and did anything regress." Built from
executed evidence, not assertion.

## Part 11 goal

> ZERO displayed questions that the chatbot cannot answer from the Knowledge Base.

**Met.** Every remaining clickable prompt returns a grounded, cited `knowledge_base` answer on a healthy
provider. The 2 that couldn't were removed.

## Displayed-prompt ledger (✓ Verified / ✗ Removed)

### Hub chips (`STARTER_CHIPS`)
| Prompt | Verdict |
|---|---|
| Who is eligible to join? | ✓ Verified (6 cits, 0.856) |
| What internships are available? | ✓ Verified (6 cits, 0.740) — replacement |
| How do I get certified? | ✓ Verified (6 cits, 0.715) |
| How are students assessed? | ✓ Verified (6 cits, 0.781) — replacement |
| Who are the program partners? | ✓ Verified (6 cits, 0.803) |
| ~~How long is the internship?~~ | ✗ Removed (0/5 grounded, `unfaithful`) |
| ~~What does the AI/ML track teach?~~ | ✗ Removed (0/4 grounded, `unfaithful`) |

### Quick-start cards (`STARTER_CARDS`)
| Prompt | Verdict |
|---|---|
| Tell me about Skills4Future. | ✓ Verified (6, 0.791) |
| What courses are available? | ✓ Verified (6, 0.835) |
| Explain the admission process. | ✓ Verified (6, 0.779) |
| Explain the internship program. | ✓ Verified (6, 0.748–0.800) |
| Tell me about certificates. | ✓ Verified (5–6, 0.606–0.631) |
| Explain assessments. | ✓ Verified (6, 0.637; 4/4 spaced) |
| Show the training schedule. | ✓ Verified (6, 0.789) |
| Explain AI for Sustainable Development. | ✓ Verified (6, 0.764) |
| Tell me about EV Technology. | ✓ Verified (5–6, 0.607–0.707) |
| Show frequently asked questions. | ✓ Verified (3, 0.718) |
| What student support is available? | ✓ Verified (6, 0.743) |
| What trainer support is available? | ✓ Verified (6, 0.829) |

### Follow-up prompts (`FOLLOWUP_PROMPTS`)
| Prompt | Verdict |
|---|---|
| Who is eligible to enroll? | ✓ Verified (6, 0.878) |
| What does the curriculum cover? | ✓ Verified (6, 0.735) |
| How are students assessed? | ✓ Verified (6, 0.781) |
| What internships are available? | ✓ Verified (6, 0.740) |
| How do I contact support? | ✓ Verified (5, 0.676) |

### Dead code
| Item | Verdict |
|---|---|
| `CAPABILITIES` (10 entries incl. "How do I access the LMS?") | ✗ Removed (never rendered + unverified) |

**Totals: 22 Verified · 2 removed prompts · 1 dead list removed · 0 unanswerable displayed prompts.**

## Multilingual (EN/HI/GU)
Grounded + cited in all three on the sampled cards; HI responses in Devanagari, GU in Gujarati script,
verified from actual answer bodies. One infra `provider_unavailable` retry, not a KB gap.

## Regression gates (executed this pass)

| Gate | Result |
|---|---|
| `tsc --noEmit` | ✅ clean |
| `eslint .` | ✅ 0 problems |
| `vitest run` | ✅ 15/15 passed (8 files) |
| `next build` | ✅ 13 routes, 103 kB shared First Load JS |
| `console.log`/`debugger`/`TODO` in touched files | ✅ 0 |

## Success-criteria checklist

- ✅ Every displayed question verified against the current KB (executed, not assumed).
- ✅ Unsupported questions removed (2 chips + 1 dead LMS prompt).
- ✅ Zero hallucination-inducing prompts remain.
- ✅ Zero unsupported starter cards.
- ✅ Professional enterprise UI preserved and refined (not redesigned).
- ✅ Responsive: code-audited, 1 defect fixed (device-lab pass recommended pre-launch).
- ✅ Zero console errors in the build/touched files.
- ✅ Zero regressions (all gates green).

## Caveats (stated, not hidden)

1. **Provider quota** (Groq free tier) intermittently returned `provider_unavailable` during testing.
   This is transient infrastructure; it was separated from KB grounding and never used to remove a
   prompt. A production generation quota removes this noise entirely.
2. **Device + screen-reader testing** was code-audited here, not run on hardware; concrete pre-launch
   passes are recommended in `RESPONSIVE_AUDIT.md` / `ACCESSIBILITY_REPORT.md`.
3. **Deploy step:** source changes are gate-verified; the running client container bakes source (no bind
   mount), so `docker compose build client && docker compose up -d --force-recreate client` is required
   to make them live. No other service is touched.
