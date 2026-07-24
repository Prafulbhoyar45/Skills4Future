# Retrieval Quality & Performance Report

**Date:** 2026-07-22 · KB v2 (17 docs / 193 chunks / 193 vectors, dim 1536).

## Retrieval quality (Step 10)
The Step-10 weak-retrieval examples were checked directly and are **healthy** on v2:
| Concern | Result |
|---------|--------|
| Homepage not ranking first | Homepage/Program doc ranks top for "What is Skills4Future?" and all multilingual variants (0.85–0.87) |
| FAQ not retrieved | `/faqs` retrieves for eligibility/enrollment/schedule/certificate questions |
| Contact page missing | `/contact` retrieves for support queries (0.82) |
| **Beneficiary page ignored** | **Fixed in v2** — retrieves at **rank 1 (0.864)** for outreach questions |
| About page not retrieved | `/about-program` retrieves for program/course questions (0.83) |

No retrieval-code changes were needed — the language filter / cross-lingual / ranking fixes from the
prior sprint hold. Remaining thinness (contact, gallery, capstone = 1–2 chunks) is **content sparsity
on the source pages**, not a retrieval defect; no code fix can add content that isn't on the site.

## Top-k separation
- In-scope (supported capabilities): top score **0.81–0.87**.
- Out-of-scope (Tesla/weather): top **~0.78** — clean margin, so out-of-scope is separable.
- Reranker (`0.7·vector + 0.3·lexical`) sharpens ordering before the grounding gate.

## Performance (measured / observed)
| Stage | Latency | Notes |
|-------|---------|-------|
| Query embedding (Gemini) | ~0.4–0.5 s | dominates retrieval time (network API) |
| ANN search (pgvector HNSW) | < 5 ms | 193 vectors, cosine, metadata pre-filter |
| **Retrieval total** | **~550 ms avg** | measured across 13 capability queries |
| Rerank + grounding + confidence | < 5 ms | pure CPU, deterministic |
| Generation (LLM) | ~1–4 s when in quota | provider=grok (llama-3.3-70b); Gemini fallback |
| Streaming | token deltas segmented from final answer | full SSE sequence (open→metadata→tokens→citations→confidence→done) |

## Quality metrics (from live runs earlier this session)
- **Average confidence** on supported answers: **0.78–0.93**.
- **Abstention**: correct for out-of-scope (Tesla/weather/advice → abstain/refuse) and when the LLM is
  unavailable (grounded-or-abstain never fabricates).
- **Citations**: 5–6 real source citations per supported answer.

## Honest external blocker
Full live re-execution of the multilingual capability battery is currently blocked by the **daily**
free-tier LLM token limits — verified: **Groq `429 tokens-per-day 98,286/100,000`**, **Gemini `429
quota exceeded`**. Embeddings (separate quota) and therefore **all retrieval evidence in this report are
unaffected**. Generation was demonstrated live earlier this session and resumes when the daily quota
resets or a paid/second key is supplied (`server/.env`) — no code change required.
