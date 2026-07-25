# Embedding Compatibility Rules

**Date:** 2026-07-24 · Implemented and tested. Covers TASK 2 (runtime validation) and TASK 4
(startup validation).

## The rule

> A query may be answered **only** if the space the runtime would embed it in is *identical* to the
> space the active KB version's vectors occupy.

Identity, not similarity. Anything else is refused.

## Why refusal, not degradation

A wrong credential raises an error. A wrong *geometry* does not: pgvector returns an ordering, the
grounding gate scores it, the reranker ranks it, citations resolve to real documents, and the
assistant answers confidently from chunks selected by a meaningless distance. There is no signal
anywhere downstream. Refusing is the only behaviour that cannot silently produce wrong answers.

## Enforcement layers

```
┌─ STARTUP ─────────────────────────────────────────────────────────────┐
│ physical column dimension  →  configured dimension        FATAL       │
│ physical index opclass     →  configured metric           FATAL       │
│ runtime space_id           →  active KB space_id          FATAL       │
│ active KB space determinable                              FATAL       │
└───────────────────────────────────────────────────────────────────────┘
┌─ READINESS (continuous) ──────────────────────────────────────────────┐
│ knowledge_base component → DOWN on mismatch → service NOT READY       │
└───────────────────────────────────────────────────────────────────────┘
┌─ PER QUERY (TTL-cached, 30 s) ────────────────────────────────────────┐
│ IncompatibleEmbeddingSpaceError before retrieval                      │
│ covers a KB activated AFTER startup                                   │
└───────────────────────────────────────────────────────────────────────┘
```

Each layer covers a window the others cannot: startup catches misconfiguration before traffic;
readiness stops a load balancer sending traffic; the per-query guard catches an activation that
happens mid-process.

## Startup checks (TASK 4)

Live output, current configuration:

```
embedding_provider_known         pass  gemini
embedding_provider_supported     pass  gemini
embedding_credential_present     pass  present
mock_embeddings_disabled         pass  disabled
credential_profile               pass  development
embedding_index_compatible       pass  vector(1536) / vector_cosine_ops
embedding_space_compatible       pass  gemini:gemini-embedding-001@1536/cosine/l2#1
                                       [e5f577f324510cd7] (kb v3, recorded)
FATAL: none
```

Physical checks run **first**: if the column or index disagrees with configuration, every space id
derived from that configuration is a fiction, so comparing them would be meaningless.

| Check | Fatal when |
|-------|-----------|
| Column dimension | `vector(N)` ≠ configured dimension |
| Index metric | index opclass ≠ configured metric |
| Space identity | runtime `space_id` ≠ active KB `space_id` |
| Determinability | active KB has no vectors, or vectors from >1 model |

### Demonstrated refusal

Selecting OpenAI against the Gemini-space KB — configuration change only, no code change:

```
adapter built    : OpenAIEmbeddingAdapter dim 1536
runtime space    : openai:text-embedding-3-small@1536/cosine/l2#1 [3eb8dc66fbf404de]
embedding_space_compatible  fail  3eb8dc66fbf404de != e5f577f324510cd7
FATAL: embedding space mismatch: runtime=openai:text-embedding-3-small@1536 ...
```

The service refuses to start. Note both spaces are 1536 — **dimension equality is not
compatibility**, which is exactly why the contract is a space and not a number.

## Runtime guard (TASK 2)

`app/ai/embeddings/space_guard.py`, called at the orchestrator boundary before retrieval.

| Property | Behaviour |
|----------|-----------|
| Placement | Orchestrator entry — retrieval, the graph and prompts are untouched |
| Cost | TTL-cached 30 s → **zero** database work in steady state |
| Mismatch | Raises `IncompatibleEmbeddingSpaceError` |
| No active KB | Passes through — retrieval abstains safely on its own |
| Database unreachable | Logs `ai.embedding_space.check_unavailable`, passes through |
| Observability | `embedding_space_id` on every `ai.query.completed` record |

**Why it raises rather than abstains:** an abstention tells the user the knowledge base lacks the
answer. That would be false — the platform is misconfigured. The failure belongs to operators, and
the message says so.

**Why a database blip is not fatal here:** the retrieval path resolves the active version itself and
abstains safely. Converting a transient blip into a hard error would be a worse outcome than an
honest abstention.

## Compatibility matrix

| Runtime space | Active KB space | Result |
|---------------|-----------------|--------|
| `gemini:gemini-embedding-001@1536/cosine/l2#1` | same | ✅ serve |
| `openai:text-embedding-3-small@1536/cosine/l2#1` | gemini@1536 | ❌ refuse — different provider/model |
| `gemini:gemini-embedding-001@1024/...` | gemini@1536 | ❌ refuse — dimension |
| `gemini:gemini-embedding-001@1536/l2/...` | …/cosine/… | ❌ refuse — metric |
| …`/none#1` | …`/l2#1` | ❌ refuse — normalization |
| …`#2` | …`#1` | ❌ refuse — schema version |
| any | KB with vectors from 2 models | ❌ refuse — indeterminate |

Every row is covered by a test.

## Test coverage

| Area | Tests |
|------|-------|
| Space identity, geometry components, metric↔opclass mapping | 23 (`test_embedding_space.py`) |
| Startup validation incl. physical column/index checks | 13 (`test_boot_validation.py`) |
| OpenAI procurement readiness + distinct space | 6 (`test_openai_embedding_readiness.py`) |
| Embedding adapter guard (no silent fallback) | 10 |
| **Suite total** | **226 passing** (was 196) |
