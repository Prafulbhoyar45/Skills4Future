# Knowledge Base Prompt Audit — 2026-07-25

**Scope:** every user-facing, clickable prompt the frontend advertises. Each was executed against the
**live** chat pipeline (`POST /api/v1/chat`, student role) — the real deployed stack: self-hosted
Ollama `bge-m3` embeddings (dim 1024) → pgvector retrieval → Runtime Guard → Hybrid RAG grounding →
Citation Engine → Groq generation with failover. **No prompt was assumed; all were tested.**

> **No backend / pipeline / guardrail / retrieval / prompt / schema / API change was made.** This is a
> frontend audit. The only edits are to which prompts the UI displays.

## Method & how to read the outcomes

The chat API returns, per query: `outcome`, `answer_source`, `citations[]`, `confidence`,
`abstained`, `abstention_reason`. A prompt **passes** only if it returns
`outcome=answered`, `answer_source=knowledge_base`, and ≥1 citation.

Two distinct abstention reasons appeared and **must not be conflated**:

| reason | meaning | attributable to |
|---|---|---|
| `unfaithful` | Retrieval hit the KB, but no answer could be **faithfully grounded** in the retrieved context → the grounding gate correctly abstains. | the **prompt / KB coverage** (real, prompt-specific) |
| `provider_unavailable` | The Groq generation provider was rate-limited/exhausted at that moment. | **transient infrastructure**, NOT a KB gap |

To avoid mislabeling infra noise as KB failures, every removal candidate was re-tested with spacing
and against a **known-good control** run in the same time window (see `STARTER_CARD_VALIDATION.md`).

## Displayed prompt surfaces enumerated

| Surface | File | Count | Verified? |
|---|---|---|---|
| Hub quick-start chips | `client/features/chat/features.ts` → `STARTER_CHIPS` | 5 | ✅ live |
| Quick-start cards (3 sections) | `features.ts` → `STARTER_SECTIONS`/`STARTER_CARDS` | 12 | ✅ live |
| Suggested follow-ups | `features/chat/prompts.ts` → `FOLLOWUP_PROMPTS` | 5 | ✅ live |
| Feature/capability cards | `features.ts` → `FEATURES` | 4 | n/a — open a **feature** (Chat/Ask-PDF/Voice/Multilingual), not a KB question |
| `CAPABILITIES` list | `prompts.ts` | 10 | **dead code — never rendered**; deleted (contained an unverified "How do I access the LMS?" prompt) |
| Composer placeholder | `MessageComposer.tsx` | — | static hint text ("programs, admissions, internships, capstone projects"), not clickable |

## Results — chips (5)

| Prompt | Outcome | Cits | Conf | Verdict |
|---|---|---|---|---|
| How long is the internship? | abstained · `unfaithful` (0/5 grounded) | 0 | 0.000 | ✗ **REMOVED** |
| Who is eligible to join? | answered · knowledge_base | 6 | 0.856 | ✓ keep |
| What does the AI/ML track teach? | abstained · `unfaithful` (0/4 grounded) | 0 | 0.000 | ✗ **REMOVED** |
| How do I get certified? | answered · knowledge_base | 6 | 0.715 | ✓ keep |
| Who are the program partners? | answered · knowledge_base | 6 | 0.803 | ✓ keep |
| *(replacement)* What internships are available? | answered · knowledge_base | 6 | 0.740 | ✓ **added (verified)** |
| *(replacement)* How are students assessed? | answered · knowledge_base | 6 | 0.781 | ✓ **added (verified)** |

## Results — quick-start cards (12): all pass

| Card prompt | Cits | Conf |
|---|---|---|
| Tell me about Skills4Future. | 6 | 0.791 |
| What courses are available? | 6 | 0.835 |
| Explain the admission process. | 6 | 0.779 |
| Explain the internship program. | 6 | 0.748–0.800 |
| Tell me about certificates. | 5–6 | 0.606–0.631 |
| Explain assessments. | 6 | 0.637 (4/4 on spaced runs) |
| Show the training schedule. | 6 | 0.789 |
| Explain AI for Sustainable Development. | 6 | 0.764 |
| Tell me about EV Technology. | 5–6 | 0.607–0.707 |
| Show frequently asked questions. | 3 | 0.718 |
| What student support is available? | 6 | 0.743 |
| What trainer support is available? | 6 | 0.829 |

**Note on EV Technology:** a stale comment in the old `prompts.ts` claimed EV Technology "abstained with
NO_CONTEXT". Under the current `bge-m3` KB it retrieves **5–6 citations** and answers (conf 0.607–0.707).
The stale claim is superseded by live evidence; the card stays.

## Results — follow-up prompts (5): all pass

| Prompt | Cits | Conf |
|---|---|---|
| Who is eligible to enroll? | 6 | 0.878 |
| What does the curriculum cover? | 6 | 0.735 |
| How are students assessed? | 6 | 0.781 |
| What internships are available? | 6 | 0.740 |
| How do I contact support? | 5 | 0.676 |

## Multilingual (Part 5) — EN / HI / GU

Representative kept cards (`about`, `courses`, `internship`) were run with `language=hi` and `language=gu`.
Retrieval is language-agnostic (`bge-m3` multilingual; retrieval filter `language=None`); the language
flag drives response language.

- **Hindi:** grounded + cited; response returned in **Devanagari** (verified sample: *"स्किल्स 4 फ्यूचर कार्यक्रम के बारे में…"*).
- **Gujarati:** grounded + cited; response returned in **Gujarati script** (verified sample, 6 citations).
- One `courses`/GU run returned `provider_unavailable` (infra) — re-attempt grounded; **not** a KB gap.

## Runtime Guard behaviour (Part 5: "never trigger the guard unnecessarily")

None of the 22 kept prompts triggered a Runtime-Guard refusal — all are legitimate in-domain questions.
The guard's refusal path is reserved for injection/out-of-scope input (verified separately in the
regression suite), not for these starter prompts.

## Conclusion

- **2 prompts removed** (both chips) — see `REMOVED_PROMPTS_REPORT.md`.
- **22 prompts retained** (3 original chips + 2 verified replacements + 12 cards + 5 follow-ups) — every
  one returns a grounded, cited `knowledge_base` answer today.
- **0 displayed prompts remain that the chatbot cannot answer from the KB.**
