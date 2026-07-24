# Runtime Retrieval Debug Report

**Date:** 2026-07-24 · Live incident investigation. **No code was modified** — the root cause was proven by observation and isolation only. Every line below is execution output.

## Incident summary

| | |
|--|--|
| **Symptom** | Nearly every question returns *"I don't have that information in the approved Skills4Future knowledge base…"* |
| **Scope** | 100% of chat queries (all languages, all topics) |
| **Root cause** | **Gemini free-tier DAILY embedding quota exhausted (1000/day)** — stage 3 failure |
| **Classification** | External dependency availability failure |
| **Knowledge base** | **Healthy** — 131 chunks / 131 embeddings, active version 3 |
| **Code defect** | **None found** |
| **Data loss** | **None** |
| **Fix** | Quota reset (automatic) or a paid tier — **no code change** |

## What was ruled OUT (with evidence)

| Hypothesis | Ruled out by |
|-----------|--------------|
| Knowledge coverage gap | The same abstention affects *"What is Skills4Future?"*, whose content is definitively in the KB; and it affects **every** query uniformly |
| Vector search broken | Isolation test returned 5 chunks at top score **1.0000** |
| Empty / corrupted knowledge base | 131 chunks **and** 131 embeddings present on the active version |
| Wrong active KB version | Active = version 3, id `500793a5…`; hits carry that exact id |
| Metadata filter over-restriction | Role filter returned 3 chunks; version scoping resolves correctly |
| Prompt or LLM fault | `provider=None` — the model is never reached |
| Injection guard misfiring | Abstention reason is `no_context`, not `unsafe`; the guard fires correctly and only on an actual injection attempt |
| Auth / transport fault | Login 200, chat 200 — responses are well-formed, just empty of context |

## What FAILED

**One component: the embedding provider.**
```
ai.embedding.failed  x6      (app/ai/embeddings/service.py:120)
ai.retrieval.failed  x6      (app/ai/graph/nodes.py, `except Exception`)
```
A 1:1 pairing across six chat requests — every retrieval failure is preceded by an embedding
failure. Direct provider probe confirms `ResourceExhausted` on the **per-day** quota metric.

## Severity assessment
**High availability impact, zero correctness impact.** The assistant never fabricated an answer; it
abstained safely on every request and returned no invented citations. The grounded-or-abstain
invariant held throughout an external outage — the system failed in the direction it was designed to
fail.

## Recovery
1. **Automatic** once the daily quota window resets — no deployment, no rollback, no data repair.
2. Verify recovery with:
   `"What is Skills4Future?"` → expect `answered` with citations and `provider=grok`.
3. If recovery is needed sooner, raise the Gemini embed quota / move to a paid tier.

## Process finding (honest)
The quota was consumed by **my own diagnostic benchmark run** in the previous cycle, not by user
traffic. Bulk embedding evaluations must not share the production API key/project, or measurement
work will keep taking the service down. Recorded as a process control, not a code change.

## No software change recommended
Per the standing rule, software changes require execution evidence that they are necessary. The
evidence here points to an **external quota**, and the application behaved correctly throughout.
Two pre-existing backlog items (**R-4/M-08** exception detail on `ai.retrieval.failed`, **M-06**
circuit breaker) would have made this incident faster to diagnose and cheaper to absorb — both are
already registered and neither caused it.
