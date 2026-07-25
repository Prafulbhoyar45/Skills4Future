# Fallback Policy

**Date:** 2026-07-25 · The precise, safety-first rules for when Hybrid Chat Mode answers from
general knowledge.

## Principle

Prefer the Knowledge Base always. Fall back to general knowledge ONLY when the KB genuinely has no
coverage — never to bypass a safety control, a deliberate refusal, or an infrastructure fault.

## Eligible (fall back to General AI)

| Reason | Meaning |
|--------|---------|
| `no_context` | Retrieval returned nothing usable for the query |
| `low_grounding` | Retrieved context was below the relevance threshold |
| `low_confidence` | A grounded answer scored below the confidence gate |

These are exactly the task's triggers: *no documents OR confidence below threshold OR insufficient
grounding.*

## NOT eligible (keep the refusal)

| Reason | Why it must never fall back |
|--------|-----------------------------|
| `unsafe` | Injection / moderation block. Answering from general knowledge would defeat the safety guard — the single most important exclusion. |
| `out_of_scope` | A deliberate policy refusal, not a coverage gap. |
| `unfaithful` | The hallucination guard fired on a grounded draft. Falling back would reward a bad grounded answer with a general one. |
| `provider_unavailable` | The generation provider is down; a fallback call would fail too. Keep the honest "temporarily unavailable" abstention. |

## Invariants

1. **A general answer never carries citations.** Enforced at construction (`citations=[]`,
   `kb_version_id=None`) and again in the UI (a `general_ai` turn renders no citations).
2. **KB answers are never modified.** Only abstentions are considered for fallback.
3. **The runtime embedding-space guard is upstream and unaffected.** A space mismatch raises before
   the graph and cannot reach the fallback.
4. **Fallback failure is safe.** Any error during the general call returns the original abstention;
   the request never 500s because of the fallback.
5. **General answers do not claim KB provenance.** The general-knowledge system prompt forbids
   citing Skills4Future materials or inventing sources.

## Partial-coverage questions — design decision (stated plainly)

The task's scenario 2 asks to "supplement with General AI only if needed, clearly distinguishing
supplemented content." This platform implements a **clean binary per answer** rather than mixing
grounded and general content inside one response:

* If the KB can ground the answer → a **Knowledge Base** answer (no supplement needed).
* If it cannot → a **General AI** answer.

Rationale: interleaving KB-grounded sentences with general-knowledge sentences in a single answer
would blur the citation boundary and risk attaching a citation to a claim it does not support —
exactly the fabrication the task forbids. A per-answer source label is unambiguous and safe. A
follow-up question that the KB *can* answer is routed to the KB independently (verified in the mixed
scenario), so a conversation naturally gets KB depth where it exists and general help where it
doesn't.

## Kill switch

`S4F_AI_HYBRID_CHAT_ENABLED=false` restores strict grounded-or-abstain. Default is true.

## Verification

Every row of the eligible/not-eligible tables is covered by a parametrized test, plus a live
injection test confirming `unsafe` refuses rather than falls back. 14 hybrid tests; 249 suite total.
