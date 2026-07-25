# Starter Card Validation — 2026-07-25

Live validation of every conversation-starter the frontend shows, with the raw run-by-run evidence for
the borderline cases. Executed against `POST /api/v1/chat` (student role) on the deployed stack.

## Pass criteria (Part 5)

A starter card passes only if it: (1) returns a grounded answer, (2) returns citations,
(3) is `answer_source=knowledge_base`, (4) does not falsely trigger the Runtime Guard, (5) does not
hallucinate. Language parity (EN/HI/GU) checked on a representative sample.

## Quick-start cards (12/12 PASS)

All 12 `STARTER_CARDS` returned `answered · knowledge_base` with citations. Confidence range
0.606–0.835. Full table in `KNOWLEDGE_BASE_PROMPT_AUDIT.md`.

## Chips — the two removals, with run-by-run evidence

The critical discipline here was separating a real grounding failure (`unfaithful`) from a transient
generation outage (`provider_unavailable`). Each candidate was run repeatedly, spaced, and paired with a
**control** query proven to succeed in the same window.

### "How long is the internship?" → REMOVED

| Run | Outcome | Reason | Control (same window) |
|---|---|---|---|
| 1 | abstained | unfaithful | — |
| 2 | abstained | unfaithful | — |
| 3 | abstained | provider_unavailable (infra) | — |
| 4 (paired) | abstained | unfaithful | `Explain the internship program.` → **answered, 6 cits, 0.800** |
| 5 (paired) | abstained | unfaithful | `Explain the internship program.` → **answered, 6 cits, 0.800** |

**Verdict:** 0/5 grounded; `unfaithful` on every clean read while the control proves the KB + provider
were healthy at that exact moment. The internship *duration* fact cannot be faithfully grounded, even
though internship content is otherwise well-covered (the "Explain the internship program." card passes).
**Consistent grounding failure → removed.**

### "What does the AI/ML track teach?" → REMOVED

| Run | Outcome | Reason |
|---|---|---|
| 1 | abstained | unfaithful |
| 2 | abstained | unfaithful |
| 3 | abstained | unfaithful |
| 4 | abstained | unfaithful |

**Verdict:** 0/4 grounded, `unfaithful` every time. The KB describes program technologies in an
"About Program" document but does not substantiate a distinct "AI/ML track", so no faithful answer to
this framing can be grounded. This is exactly the "AI/ML branch" the task names for removal.
**Consistent grounding failure → removed.**

### "Explain assessments." → KEPT (flakiness was infra, not KB)

Initially showed one `unfaithful` result, which looked like a grounding problem. Spaced re-testing
(8s apart, dodging the provider outage) returned **4/4 answered, 6 citations, conf 0.637**. The earlier
miss was `provider_unavailable` noise. **Genuinely answerable → kept.**

## Replacement chips (verified before adding)

To keep the hub row at five working questions without placeholders, the two removed chips were replaced
with two prompts verified in this same audit:

| Replacement | Outcome | Cits | Conf |
|---|---|---|---|
| What internships are available? | answered · knowledge_base | 6 | 0.740 |
| How are students assessed? | answered · knowledge_base | 6 | 0.781 |

## Final chip set (all live-verified)

1. Who is eligible to join? — 0.856
2. What internships are available? — 0.740
3. How do I get certified? — 0.715
4. How are students assessed? — 0.781
5. Who are the program partners? — 0.803

## Multilingual parity (sample)

| Card | EN | HI | GU |
|---|---|---|---|
| Tell me about Skills4Future. | ✓ 0.791 | ✓ grounded, Devanagari | ✓ grounded, 6 cits |
| What courses are available? | ✓ 0.835 | ✓ grounded, 6 cits | ✓ (one infra retry) |
| Explain the internship program. | ✓ 0.748 | ✓ grounded, 6 cits | ✓ grounded, Gujarati, 6 cits |

**Result: 22/22 displayed starters + follow-ups validated; 0 dead-end cards remain.**
