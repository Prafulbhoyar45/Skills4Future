# Provider Governance Report

**Date:** 2026-07-24 · How provider selection is constrained so a misconfiguration cannot silently
degrade answer quality.

## 1. Supported providers — explicit, not implied

| Role | Supported | Enforcement |
|------|-----------|-------------|
| Embedding | `gemini` only | `SUPPORTED_EMBEDDING_PROVIDERS` — boot-fatal otherwise |
| Generation | `gemini`, `grok` | `SUPPORTED_GENERATION_PROVIDERS` — boot-fatal otherwise |

"Supported" means a real adapter exists. Previously any other value silently produced
`MockEmbeddingProvider`, and `.env.example` shipped `S4F_AI_EMBEDDING_PROVIDER=ollama` — so the
documented configuration led straight into the trap.

## 2. Why silent substitution is the dangerous failure

A wrong *credential* produces an error. A wrong *embedding model* produces **no error at all**:
pgvector still returns an ordering, the grounding gate still sees a top score, the model still
writes a fluent answer, and citations still resolve to real documents. The output is confidently
cited and wrong.

Nothing downstream can detect it, which is why it is caught at startup and nowhere else.

## 3. Governance rules now enforced

| Rule | Severity | Where |
|------|:--------:|-------|
| Unknown provider name | **FATAL** | `validate_provider_selection` |
| Known but unsupported provider (no adapter) | **FATAL** | `validate_provider_selection` |
| Missing credential for the selected provider | **FATAL** | `validate_provider_selection` |
| Mock embeddings enabled in production | **FATAL** | `validate_mock_providers_disabled` |
| Stored vectors incompatible with runtime model/dims | **FATAL** | `validate_vector_space_compatibility` |
| Production environment on a non-production credential profile | **FATAL** | `_validate_credential_isolation` |
| Provider quota exhausted at boot | **WARN** → NOT READY | `verify_embedding_capability` / `verify_generation_capability` |
| Embedding factory asked for a provider with no adapter | **ValueError** | `build_embedding_adapter` |

## 4. Vector-space compatibility

```sql
SELECT DISTINCT e.embed_model_version, vector_dims(e.vector)
FROM embeddings e JOIN chunks c ON c.id = e.chunk_id
JOIN kb_versions v ON v.id = c.kb_version_id WHERE v.is_active;
```

Compared against `{embedding_provider}:{embedding_model}` and
`S4F_DB_EMBEDDING_DIMENSION`. Current state: `gemini:gemini-embedding-001 | 1536` for all 131
vectors — matches. Any divergence aborts startup with both values in the message.

Tested for provider mismatch, dimension mismatch, and the matching case.

## 5. Mock provider containment

`MockEmbeddingProvider` is reachable only when `S4F_AI_ALLOW_MOCK_EMBEDDINGS=true`, which:

* defaults to **false**;
* is **boot-fatal** in production;
* logs `ai.embedding.mock_provider` at WARNING whenever it is used.

Live check: `build_embedding_adapter(ProviderType.OLLAMA)` → `ValueError: No embedding adapter for
provider 'ollama'. Refusing to fall back to deterministic mock vectors…`

This matters beyond serving: the same factory feeds `ingestion/loader/orchestrator.py`, so the old
behaviour could have written mock vectors into the corpus — corruption that would outlive the
misconfiguration.

## 6. Provider capability, measured

| Provider | Chat | Embeddings | Rate-limit headers | Quota-free probe |
|----------|:----:|:----------:|:------------------:|------------------|
| Groq (as `grok`) | ✅ | ❌ **none** (404 `model_not_found`; 0 of 15 models) | ✅ `x-ratelimit-*` | `GET /models` |
| Gemini | ✅ | ✅ `gemini-embedding-001` @1536 | ❌ none | `list_models` (56 models) |

Groq's lack of an embeddings endpoint is why the embedding provider was not migrated; see
`PROVIDER_MIGRATION_REPORT.md`.

## 7. Test coverage

| Area | Tests |
|------|-------|
| Boot validation (provider/creds/mock/vector-space/enforcement) | 10 |
| Provider status, readiness truthfulness, credential isolation | 23 |
| Embedding adapter guard | 10 |
| GraphState routing contract | 4 |
| **Total added** | **47** |
