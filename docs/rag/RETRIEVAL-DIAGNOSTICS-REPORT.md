# Retrieval Diagnostics Report

**Date:** 2026-07-22 · Method: instrumentation + A/B evidence (no guessing). Tooling: `server/scripts/diag_retrieval.py` (embeddings + pgvector only — quota-immune).

## Headline
The reported symptom — *"What is Skills4Future?" incorrectly abstains* — is **not a retrieval
failure.** Retrieval is healthy. Two independent, evidence-backed causes were found:

1. **English abstention = Gemini LLM quota (HTTP 429), not retrieval.**
2. **Hindi/Gujarati abstention = the retrieval language pre-filter excluding the English KB.**

## Evidence

### 1. Provider quota (the English symptom)
- Live chat abstained with `abstention_reason = provider_unavailable` (not `no_context`).
- Server log: `ai.provider.fallback gemini → ollama` on every turn.
- Direct probe: `gemini-2.5-flash → 429 ResourceExhausted "exceeded your current quota", retry_delay ~53s`.
- **Embeddings still succeed** (dim 1536) — a *separate* quota — so retrieval is unaffected.
- Conclusion: when the LLM is rate-limited, the graph correctly abstains (grounded-or-abstain holds).
  This is an **external free-tier limit**, not a pipeline defect.

### 2. Retrieval actually returns the homepage (top-k, real scores)
Query embedded with `retrieval_query`, searched against the published KB (`kb 94f5ce7c`, 192 vectors, dim 1536):

| Query | top score | homepage in top-k? |
|-------|-----------|--------------------|
| "What is Skills4Future?" | 0.850 | ✅ (rank 3) |
| "Tell me about Skills4Future" | 0.857 | ✅ |
| "स्किल्स4फ्यूचर क्या है?" (HI) | 0.868 | ✅ **rank 1** |
| "સ્કિલ્સ4ફ્યુચર શું છે?" (GU) | 0.864 | ✅ **rank 1** |
| "Skills4Future kya hai?" (HI-roman) | 0.861 | ✅ **rank 1** |
| "Skills4Future shu chhe?" (GU-roman) | 0.853 | ✅ **rank 1** |
| Tesla (out-of-scope) | 0.775 | (lower — good separation) |

The multilingual embedding model retrieves the English content **cross-lingually with no translation**.

### 3. A/B — the multilingual bug is the language filter
Hindi query, varying the filter's `language`:

| filter language | hits | top |
|-----------------|------|-----|
| `hi` (detected query lang) | **0** | 0.000 |
| `en` | 6 | 0.868 |
| `None` | 6 | 0.868 |

The retrieval node was passing the **query's** detected language (`hi`) into the pre-filter, which
requires `chunk_metadata.language == 'hi'`. The KB is English-only → 0 chunks → forced abstention.

### 4. Checklist (Step 2) — dispositioned with evidence
| Check | Finding |
|-------|---------|
| Metadata filters | Role filter OK (trainer ∈ role_scopes). **Language filter was the bug.** |
| Minimum similarity / grounding threshold | 0.35 — safely below all in-scope scores; not the cause |
| Role filters | OK — chunks scoped to STUDENT/TRAINER/ADMIN/STAKEHOLDER |
| Language filters | **Root cause for HI/GU** (see A/B) |
| Chunk boundaries | Fine — homepage intro chunk present and retrievable |
| Published KB version | 1 active (`94f5ce7c`), 16 docs / 192 chunks / 192 vectors, 0 orphans |
| Vector dimensions | 1536 (matches schema and query embedding) |
| Query normalization | Fine (NFC normalizer) |
| Reranker | Works; note it dilutes cross-lingual scores (see Improvements report) |

## Score separation (raw vector, top-k)
In-scope questions: **0.815–0.87**. Out-of-scope questions: **0.763–0.794**. Clean gap at the vector
level (dilutes after reranking — see Improvements report).
