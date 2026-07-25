# Provider Migration Report

**Date:** 2026-07-24 · Every provider claim below is a probe result, not an assumption.

## 1. Runtime provider audit (traced from the config loader through to the network call)

| Concern | Provider | Model | Where it is selected | Verified |
|---------|----------|-------|----------------------|:--------:|
| Query + document embeddings | **gemini** | `gemini-embedding-001` @1536 | `AISettings.embedding_provider` → `build_embedding_adapter` → `GeminiEmbeddingAdapter` | ✅ traced |
| Chat generation | **grok** (Groq Cloud, OpenAI-compatible) | `openai/gpt-oss-120b` | `AISettings.llm_provider` → `ProviderRouter` → `GrokLLMAdapter` | ✅ traced |
| Reranking | **none — local** | `HeuristicReranker` | `build_orchestrator` | ✅ no API call |
| Fallback chain | `[grok, ollama]` | — | `ProviderRouter._chain()` | ⚠️ see §5 |

Gemini's remaining runtime footprint is confined to four files — `providers/adapters.py`,
`providers/base.py`, `config/settings.py`, `persistence/enums.py` — i.e. the provider/config layer
only. **No Gemini dependency leaks into the graph, retriever, or API layer.** Chat generation was
already fully migrated to Grok; embeddings are the sole remaining Gemini call.

## 2. Does Grok support embeddings? — **No. Empirically disproved.**

```
GET  https://api.groq.com/openai/v1/models      -> 200, 15 models, EMBEDDING models: NONE
POST https://api.groq.com/openai/v1/embeddings  -> 404
     {"error":{"message":"The model 'text-embedding-3-small' does not exist
                or you do not have access to it.","code":"model_not_found"}}
```

This triggers the directive's branch: *do not fake embeddings; keep the vector database as-is;
select a supported embedding provider.* That branch was evaluated in full — and **correctly ends in
"change nothing about embeddings."** The reasoning is below, because the conclusion is not obvious.

## 3. Why no alternative embedding provider was adopted

| Candidate | Verdict | Evidence |
|-----------|:-------:|----------|
| Groq | ✗ impossible | No embeddings endpoint (§2) |
| OpenAI | ✗ unavailable | `openai_api_key` present = **False** — no credential in this environment |
| Anthropic | ✗ unavailable | `anthropic_api_key` present = **False**; Anthropic ships no embedding API |
| Local model | ✗ unavailable | `sentence_transformers`, `torch`, `transformers`, `fastembed`, `onnxruntime`, `llama_cpp` — **all not installed** |
| Another Gemini model | ✗ incompatible | Quota is per-model, so a sibling model has its own budget — but it emits a *different* vector space (below) |

**The decisive constraint is the embedding space, not the credential.** All 131 stored vectors are
`gemini:gemini-embedding-001 @ 1536` (verified: `SELECT DISTINCT embed_model_version,
vector_dims(vector) FROM embeddings`). Embedding a *query* with any different model places it in a
different geometry; cosine similarity against the stored vectors is then meaningless. The system
would not error — it would return confidently-cited nonsense. That is strictly worse than the
current honest abstention.

Adopting a different provider therefore **requires re-embedding all 131 chunks into a new KB
version**, which the directive rules out ("do not regenerate embeddings unless absolutely
required") and which no available credential could perform anyway. The pgvector column is a fixed
`vector(1536)`, so a 384/768-dim local model could not even be stored without a forbidden schema
change.

## 4. Critical defect found while evaluating the switch

`build_embedding_adapter` had exactly **one** real branch (Gemini); every other provider fell
through to `return MockEmbeddingProvider()`. Setting `S4F_AI_EMBEDDING_PROVIDER=openai` would have
*appeared* to fix the outage — no error, retrieval returning chunks — while serving **exactly the
faked embeddings the directive forbids**.

The hazard was reachable from shipped documentation: `.env.example` specified
`S4F_AI_EMBEDDING_PROVIDER=ollama`. Worse, the same factory feeds the ingestion loader
(`ingestion/loader/orchestrator.py:69`), so a mis-set provider would have **written mock vectors
into the embeddings table** — silent corpus corruption, not just a bad session.

**Fix applied:** fail fast with an explanatory error; the deterministic mock remains reachable for
tests/offline behind an explicit `S4F_AI_ALLOW_MOCK_EMBEDDINGS=true` (default **false**). Pinned by
10 tests in `tests/ai/test_embedding_adapter_guard.py`.

## 5. Fallback chain is non-functional

`[grok, ollama]` — but ollama raises `RuntimeError: ollama not installed (ai-providers extra)`.
There is effectively **no fallback**: the chain costs ~3.8 s of retries per request and then
abstains. Recorded against existing backlog item **M-06** (circuit breaker); not fixed here, as no
execution evidence shows a second chat provider is provisioned.

## 6. Changes made (all config or safety; none to architecture, retrieval, or the KB)

| # | Change | File | Justification |
|---|--------|------|---------------|
| 1 | Rotated `GROK_API_KEY` | `server/.env` (git-ignored) | Directed |
| 2 | `S4F_AI_CHAT_MODEL` → `openai/gpt-oss-120b` | `server/.env` | Restores generation — the exhausted model had 20 tokens left |
| 3 | Fail-fast embedding factory + `allow_mock_embeddings` | `adapters.py`, `settings.py` | Prevents silent fake embeddings and loader corpus corruption |
| 4 | 10 regression tests | `tests/ai/test_embedding_adapter_guard.py` | Pins the guard |
| 5 | Corrected provider docs, documented Grok vars | `.env.example` | Documented config would otherwise fail fast or silently mock |

**Not changed:** architecture, LangGraph, retrieval, chunking, prompts, DB schema, the vector
database, and all 131 stored embeddings.

## 7. Secret handling

The key exists **only** in `server/.env`, confirmed git-ignored. A targeted scan of the working tree
(excluding `.git`, `.venv`, `node_modules`) finds it in no other file. `.env.example` carries
placeholders only (`gsk_xxxxxxxxxxxxxxxxxxxxxxxxx`). The key was never printed, logged, or committed
at any point in this work.
