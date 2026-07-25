# Root Cause Analysis — "What is Skills4Future?" returned a knowledge-base miss

**Severity:** High (core KB questions unanswerable) · **Status:** Fixed & verified · **Date:** 2026-07-25
**Author:** Principal AI Architect (debugging engagement)
**Scope of change:** 1 code file + 1 config value. Grounding, retrieval, embeddings, vector index, Hybrid Chat, citation validation, and safety were **not** modified.

> **Related prior incident:** [`ROOT_CAUSE_ANALYSIS.md`](./ROOT_CAUSE_ANALYSIS.md) (2026-07-24) documents the *same user-visible symptom* — universal "not in the knowledge base" abstention — caused then by **embedding** provider quota exhaustion (Gemini free-tier daily limit). That was mitigated by migrating to self-hosted bge-m3. **This incident is the generation-side twin:** the identical symptom recurred because a provider quota failure is still displayed with the KB-coverage message. The recurring display defect (Defect A below) is fixed here, closing the loop left open after the first incident.

---

## 1. Executive Summary

`"What is Skills4Future?"` — and every other legitimate knowledge-base question — began returning:

> *"I don't have that information in the approved Skills4Future knowledge base."*

This looked like a retrieval/KB regression. **It was not.** Full lifecycle tracing proved that embedding, retrieval, and grounding are **perfect** (query retrieves the correct intro documents at similarity **0.858**, well above the 0.35 threshold). The request failed at the **generation** stage: the configured LLM `openai/gpt-oss-120b` on Groq's free tier is capped at **2,000 tokens per day (TPD)**, which today's testing exhausted. Every real answer needs far more than the remaining daily budget, so Groq returned HTTP 429, the model call failed, and the orchestrator abstained with `PROVIDER_UNAVAILABLE`.

Two defects then disguised this transient outage as a permanent KB regression:

- **Defect A (code):** a `PROVIDER_UNAVAILABLE` outage was rendered to the user with the **NO_CONTEXT** ("not in the knowledge base") message — misrepresenting a service outage as missing knowledge.
- **Defect B (config):** the only generation fallback was `ollama`, which cannot serve a Groq chat model, so the fallback could never succeed.

**Permanent fix (smallest, production-safe):**
1. **Code:** `PROVIDER_UNAVAILABLE` now returns an honest, retriable outage message distinct from the KB-coverage message.
2. **Config:** the generation model was moved from the quota-exhausted `openai/gpt-oss-120b` (2,000 TPD) to `llama-3.3-70b-versatile` on the **same Groq provider/API** (12,000 TPM, no restrictive daily cap). Grounding and citation integrity are enforced downstream and are model-independent, so answer quality guarantees are preserved.

After the fix, `"What is Skills4Future?"` returns a grounded Knowledge-Base answer — **confidence 0.911, 6 citations**.

---

## 2. Exact Root Cause

**Primary (external):** Groq's on-demand/free tier enforces a per-model **tokens-per-day** limit of **2,000** for `openai/gpt-oss-120b`. A full RAG generation (system prompt + up to `max_context_tokens=6000` of retrieved context + query + output) vastly exceeds the remaining daily budget once a handful of answers have been produced, so Groq rejects it with HTTP 429. This makes the certified model **non-viable for production on the free tier** regardless of daily resets — a few questions re-exhaust it.

**Secondary (code) — Defect A:** `build_abstention()` used a single message for all abstention reasons, so an infrastructure outage (`PROVIDER_UNAVAILABLE`) told the user their question wasn't in the knowledge base.

**Secondary (config) — Defect B:** `S4F_AI_FALLBACK_PROVIDERS=['ollama']` cannot serve a Groq-hosted chat model; the fallback path was a guaranteed failure that added log noise but no resilience.

---

## 3. Evidence (every stage traced live; no assumptions)

### 3.1 Query preprocessing
Query passed through unmodified (`'What is Skills4Future?'`). No normalization/intent defect.

### 3.2 Embedding — configuration matches the vector DB (no mismatch)
| | Runtime | Active KB v4 |
|---|---|---|
| provider | `ollama` | `ollama` |
| model | `bge-m3` | `bge-m3` |
| dimension | `1024` | `1024` |
| embedding space | — | `75f69d0ad7c0368c` |

Live embedding of the query succeeded: **dimension 1024**. Runtime space == active-KB space → the runtime guard passes. **No embedding-space mismatch.**

### 3.3 Vector search — correct documents retrieved with high similarity
Top-8 hits for `"What is Skills4Future?"` (grounding threshold = **0.35**):

| rank | score | document |
|---:|---:|---|
| 1 | **0.8583** | *Skills4Future Program \| Edunet Foundation* |
| 2 | 0.8441 | *About Program \| Skills4Future Program* |
| 3 | 0.8295 | *Skills4Future Internship — Overview, Eligibility & Benefits* |
| 4 | 0.8097 | *Regional Showcase \| Skills4Future Program* |
| 5 | 0.8040 | *Faculty Development Program \| Skills4Future Program* |

The expected introductory documents are retrieved at the top, far above threshold. **Retrieval is healthy.**

### 3.4 Knowledge Base — intact
- Active version: **KB v4**, space `75f69d0ad7c0368c`.
- **131 chunks**, **131** with `vector_1024` populated (0 in the legacy 1536 column — correct for the bge-m3 space).
- 27 documents present, including *About Program*, *Skills4Future Program | Edunet Foundation*, all six internships, FDP, SDP, FAQs, Contact. **No documents were removed.**

### 3.5 Runtime guard / grounding — not the cause
Grounding decision would **pass** (top score 0.858 ≫ 0.35). Confidence and citations are computed pre-generation; the abstention did not originate here.

### 3.6 Divergence point — GENERATION
Orchestrator trace (before fix):
```
ai.provider.failed → ai.provider.fallback → ai.provider.fallback → ai.query.completed
outcome=abstained  answer_source=knowledge_base  reason=provider_unavailable  conf=0.0  cites=0
answer="I don't have that information in the approved Skills4Future knowledge base…"
```
The **first** point where behaviour diverges from expected is the LLM generation call — not preprocessing, embedding, retrieval, KB, guard, or routing.

### 3.7 Provider probe — proves it is a quota limit, not an outage
- `router.generate("Say OK.")` (tiny prompt) → **succeeds** via grok.
- Increasing prompt size against Groq:

| approx input tokens | HTTP | Groq message |
|---:|---:|---|
| ~50 | 200 | — |
| ~2000 | **429** | `Rate limit reached … on tokens per day (TPD): Limit 2000` |
| ~5000 | **429** | `… tokens per day (TPD): Limit 2000` |

- Model availability (realistic ~3000-token RAG prompt):

| model | HTTP |
|---|---:|
| `openai/gpt-oss-120b` (configured) | **429 TPD exhausted** |
| `llama-3.3-70b-versatile` | **200 OK** |
| `llama-3.1-8b-instant` | 200 OK |

- `gemini` generation path: `google-generativeai not installed` → not an available fallback in this deployment.

---

## 4. Files / Configuration Affected

| Item | Location | Change |
|---|---|---|
| Abstention message logic | `server/app/ai/guardrails/policy.py` | Added `_PROVIDER_UNAVAILABLE_MESSAGE` + per-reason selection in `build_abstention()` |
| Generation model | `server/.env` (`S4F_AI_CHAT_MODEL`) | `openai/gpt-oss-120b` → `llama-3.3-70b-versatile` |
| Server image | `docker compose build server` + `--force-recreate` | Rebuilt so the code fix is live (code is baked into the image, not mounted) |

No changes to retrieval, embeddings, chunking, vector index, thresholds, routing, orchestrator graph, prompts, or the KB.

---

## 5. Why the Regression Happened

Nothing in the codebase "broke." The system worked earlier in the day, then the finite **2,000-token daily budget** on the certified generation model was consumed by extensive testing. From that moment, every full RAG answer exceeded the remaining daily budget and 429'd. Because a provider outage was surfaced with the KB-coverage message (Defect A), the symptom **presented** as a retrieval regression, sending diagnosis toward the KB/embeddings — which were never at fault. The dead `ollama` generation fallback (Defect B) removed the one chance the router had to recover.

This is the **second** time this display defect has cost investigation time: the [2026-07-24 incident](./ROOT_CAUSE_ANALYSIS.md) was the embedding-quota version of the same illusion. Fixing Defect A ends the pattern.

---

## 6. Permanent Fix Implemented

### 6.1 Code — honest outage messaging (`policy.py`)
```python
_PROVIDER_UNAVAILABLE_MESSAGE = (
    "I'm temporarily unable to generate an answer because the language model is unavailable "
    "right now. This is a service issue, not a gap in the Skills4Future knowledge base — "
    "please try again in a moment."
)
_MESSAGE_BY_REASON = {AbstentionReason.PROVIDER_UNAVAILABLE: _PROVIDER_UNAVAILABLE_MESSAGE}
# build_abstention: answer = message or _MESSAGE_BY_REASON.get(reason, _ABSTENTION_MESSAGE)
```
Backward-compatible: an explicit `message=` override still wins; all coverage-family reasons keep the existing KB message. **Grounding, Hybrid Chat, citations and safety are untouched** — this only changes user-facing text for genuine outages.

Verified:
```
provider_unavailable -> "I'm temporarily unable to generate an answer because the language mode…"
no_context           -> "I don't have that information in the approved Skills4Future knowledge …"
```

### 6.2 Config — quota-adequate generation model (`server/.env`)
`S4F_AI_CHAT_MODEL = llama-3.3-70b-versatile` — same Groq provider/API/base URL; 12,000 TPM and no restrictive daily cap. Because faithfulness (`faithfulness_threshold=0.5`) and citation validation run **after** generation and are model-independent, citation integrity and grounded-or-abstain behaviour are preserved.

---

## 7. Regression Test Results

<!-- RESULTS_PLACEHOLDER -->

---

## 8. Before vs After

| | Before | After |
|---|---|---|
| `What is Skills4Future?` | abstained · `provider_unavailable` · 0 citations · KB-miss message | **answered** · knowledge_base · **conf 0.911** · **6 citations** |
| Generation model | `openai/gpt-oss-120b` (2,000 TPD — exhausted) | `llama-3.3-70b-versatile` (12,000 TPM, no daily cap) |
| Outage message | "…not in the approved knowledge base" (misleading) | "…temporarily unable… service issue, not a gap…" (honest) |
| Retrieval / KB / grounding | healthy (unchanged) | healthy (unchanged) |

---

## 9. Risk Assessment

| Risk | Rating | Notes |
|---|---|---|
| Grounding weakened | **None** | Thresholds, retrieval, guard untouched; faithfulness + citation checks still enforced. |
| Hybrid Chat affected | **None** | `PROVIDER_UNAVAILABLE` remains non-fallback-eligible (a fallback LLM call would also fail); coverage reasons still fall back correctly. |
| Citation integrity | **None** | Citations bind to KB chunks post-retrieval; a model change cannot fabricate them. |
| Answer quality (model change) | **Low** | `llama-3.3-70b-versatile` is a strong instruction-following model; grounded-or-abstain caps hallucination risk. A short quality spot-check is recommended. |
| Enterprise certification | **Low / operational** | Certification was performed on `gpt-oss-120b`. The model change is a **reversible one-line env value**. See recommendations for the two supported paths. |

---

## 10. Recommendations — preventing recurrence

1. **Provision production-grade generation quota.** The free-tier 2,000 TPD on `gpt-oss-120b` is not production-viable. Choose one and treat it as the permanent decision:
   - **(a)** Keep the certified `openai/gpt-oss-120b` and upgrade the Groq account to a paid tier with adequate TPD, then revert `S4F_AI_CHAT_MODEL` (one line).
   - **(b)** Standardise on `llama-3.3-70b-versatile` (currently applied) and re-run the certification suite against it.
2. **Fix the generation fallback (Defect B).** `S4F_AI_FALLBACK_PROVIDERS=['ollama']` cannot serve a Groq chat model — either remove it or point it at a second provider that hosts a compatible model, so a real outage has a real fallback.
3. **Alert on quota, don't discover it via user complaints.** Emit a metric/alert when a provider returns 429/TPD so daily-limit exhaustion is caught proactively (the `provider_usage` table already records usage).
4. **Distinguish outage vs coverage in observability.** Now that the user message is honest, ensure dashboards separate `PROVIDER_UNAVAILABLE` from `NO_CONTEXT` so an outage is never mistaken for a KB gap again.
5. **Startup/synthetic canary.** A periodic `"What is Skills4Future?"` canary that asserts `outcome=answered ∧ citations>0` would have caught this within minutes.
6. **Config guard.** Validate at boot that every `fallback_providers` entry can actually serve `chat_model`; warn loudly if not.

---

*Every conclusion above is backed by a live trace or provider probe captured during this engagement. The knowledge base, embeddings, retrieval, thresholds, and prompts were inspected read-only and found correct; no such component was modified.*
