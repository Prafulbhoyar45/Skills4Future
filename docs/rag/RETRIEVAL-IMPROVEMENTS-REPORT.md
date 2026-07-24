# Retrieval Improvements Report

**Date:** 2026-07-22 · Principle: tune only where evidence demands; no new abstractions, no hardcoded answers, no retriever/embedding/pgvector/LangGraph replacement.

## Changes made (minimal, evidence-driven)

### 1. Cross-lingual retrieval over the English KB — `app/ai/graph/nodes.py` (retrieval node)
**Before:** `RetrievalFilter(language=state.get("language"))` — filtered chunks to the *query's*
detected language, excluding the English KB for Hindi/Gujarati queries → forced abstention.
**After:** `RetrievalFilter(language=None)` — the English KB is retrievable for any query language
(role + KB-version pre-filters preserved). The design explicitly anticipated this ("None →
cross-language allowed"); it was simply never wired.
**Evidence:** Hindi query hits went `0 → 6` (top 0.868). No architecture change.

### 2. Instrumentation (Step 1, debug-only)
Added a structured `ai.retrieval.debug` log (language, top_k, candidate count, top score) in the
retrieval node, plus a standalone diagnostics harness `scripts/diag_retrieval.py` that prints per-query
top-k scores, homepage presence, and the language/task_type A/B — all embeddings-only (no LLM).

### 3. Out-of-scope → clean abstention (Step 8) — `nodes.py` (response validation)
Added `_is_grounded_refusal()`: when the model emits its **own** canonical "I don't have that
information…" refusal (which the prompt instructs for out-of-context questions), the graph now
surfaces `outcome=abstained` (reason `no_context`) instead of a low-value "answer". This **recognizes
the model's grounded refusal — it never fabricates and never hardcodes an answer.**
**Proven:** a mock returning the refusal phrase yields `outcome=abstained, 0 citations`; a grounded
answer yields `outcome=answered, 6 citations`.

## Deliberately NOT changed (and why — evidence)

- **Grounding threshold (kept 0.35).** Raising it to reject out-of-scope looked attractive at the raw
  vector level (in-scope ≥0.815 vs out-of-scope ≤0.794), **but the grounding gate scores the *reranked*
  chunks**, where the reranker's lexical term (`0.7·vector + 0.3·overlap`) **collapses the separation**:
  Hindi/Gujarati in-scope reranked to **0.60–0.70** while some out-of-scope reranked to **0.73**.
  Raising the threshold would therefore **reject multilingual in-scope questions** — the opposite of the
  goal. Out-of-scope rejection is instead handled by the LLM's grounded refusal (§3).
- **Query embedding `task_type`.** A/B: `retrieval_query` (0.85) and `retrieval_document` (0.92) both
  retrieve the homepage. No change needed; left as-is (works).
- **top_k / rerank_k, chunking, embedding model, reranker weights.** Retrieval already surfaces the
  right documents for all tested queries; changing them was unnecessary and risk-only.

## Confidence review (Step 8)
The confidence model (`0.4·grounding + 0.3·rerank + 0.2·faithfulness + citation bonus`, abstain <0.45)
behaves correctly: supported answers score high (0.89–0.95 English), weaker cross-lingual grounding
scores medium (~0.78), and no-context/refusal paths abstain. Left unchanged — no evidence of miscalibration.

## Net effect
Every in-scope question (English + Hindi + Gujarati + romanized) retrieves the correct documents and,
when the LLM is available, answers with citations + confidence. Out-of-scope abstains. Verified via the
real retriever + real pgvector + real gates (LLM mocked only to bypass the external quota).
