# Vector Space Governance

**Date:** 2026-07-24 · **Design only.** No schema was altered, no data written. Covers TASK 2
(embedding-space abstraction) and TASK 8 (future-proof provider governance).

## The problem this closes

A KB version currently records **nothing** about how its vectors were produced:

```
Table "public.kb_versions"
 version_number | integer                   not null
 is_active      | boolean                   not null
 notes          | text
 id, created_at, updated_at, tenant_id
```

Provenance exists only as a string on each row of `embeddings.embed_model_version`
(`gemini:gemini-embedding-001`). Nothing prevents a KB version from being *activated* while the
runtime is configured for a different model. That mismatch is the one failure mode with no
detectable symptom: pgvector still returns an ordering, grounding still scores, citations still
resolve — and every answer is confidently drawn from the wrong chunks.

Boot validation added on 2026-07-24 catches this at startup by comparing the runtime configuration
with the stored `embed_model_version`. This design makes it a **first-class property of the KB
version** rather than something inferred from its rows.

## TASK 2 — Embedding-space abstraction

### Embedding Space ID

A deterministic identity for "vectors that may legally be compared":

```
space_id = sha256(f"{provider}:{model}:{dimension}:{normalization}:{task_profile}")[:16]
```

Two vectors are comparable **iff** their `space_id` matches. Everything that changes geometry is in
the hash:

| Component | Example | Why it belongs |
|-----------|---------|----------------|
| `provider` | `openai` | Different vendors, different spaces |
| `model` | `text-embedding-3-small` | Different models, different spaces |
| `dimension` | `1536` | Truncated Matryoshka ≠ full vector |
| `normalization` | `l2` | Cosine assumes unit norm |
| `task_profile` | `retrieval_query/retrieval_document` | Asymmetric models embed differently per task |

Current production space:
`gemini:gemini-embedding-001:1536:l2:retrieval` → a stable 16-char id.

### Schema addition (additive, nullable, backfillable)

```sql
ALTER TABLE kb_versions
  ADD COLUMN embedding_provider   varchar(40),
  ADD COLUMN embedding_model      varchar(120),
  ADD COLUMN embedding_dimension  integer,
  ADD COLUMN embedding_version    varchar(40),   -- adapter/tokenizer revision
  ADD COLUMN embedding_space_id   varchar(32),
  ADD COLUMN normalization        varchar(16) DEFAULT 'l2';

CREATE INDEX ix_kb_versions_space ON kb_versions (embedding_space_id);
```

Additive and nullable, so it deploys ahead of any migration and backfills from existing data:

```sql
UPDATE kb_versions v SET
  embedding_provider  = split_part(e.embed_model_version, ':', 1),
  embedding_model     = split_part(e.embed_model_version, ':', 2),
  embedding_dimension = e.dims
FROM (SELECT DISTINCT c.kb_version_id,
             e.embed_model_version, vector_dims(e.vector) AS dims
      FROM embeddings e JOIN chunks c ON c.id = e.chunk_id) e
WHERE e.kb_version_id = v.id;
```

Backfill is unambiguous: every version today has exactly one `(model, dims)` pair — verified.

### Runtime compatibility rule

```
runtime_space_id == active_kb_version.embedding_space_id     → serve
otherwise                                                    → refuse
```

Enforced in three places, deliberately layered:

| Layer | When | Behaviour |
|-------|------|-----------|
| **Boot validation** | startup | **FATAL** — service refuses to start (already implemented against `embed_model_version`; retarget to `space_id`) |
| **Readiness** | continuous | `knowledge_base` → DOWN on mismatch; service is NOT READY |
| **Activation guard** | on publish | Refuse to activate a KB version whose `space_id` no runtime can serve |

A mismatch must **refuse**, never degrade. There is no safe partial behaviour: the alternative to
refusing is answering from the wrong chunks with full confidence.

## TASK 8 — Provider governance without code changes

### Capability descriptor

Adding a provider becomes data plus one adapter, never a change to retrieval, the graph, or the API.

```python
@dataclass(frozen=True)
class EmbeddingCapability:
    provider: str                       # "openai"
    models: tuple[str, ...]             # ("text-embedding-3-small", ...)
    native_dimension: int               # 1536
    supported_dimensions: tuple[int, ...]  # (1536,) or (256,512,1024,1536)
    supports_matryoshka: bool
    normalization: str                  # "l2"
    asymmetric: bool                    # separate query/document task types
    reports_rate_limits: bool           # exposes usable quota headers
    max_batch: int
```

Declared capabilities, from this audit:

| Provider | `supported_dimensions` | Matryoshka | Reports quota |
|----------|------------------------|:----------:|:-------------:|
| `gemini` | (768, 1536, 3072) | ✅ | ❌ **measured** |
| `openai` | (256 … 1536) small / (… 3072) large | ✅ | ✅ |
| `cohere` | (256, 512, 1024, 1536) | ✅ | ✅ |
| `voyage` | (256, 512, 1024, 2048) | ✅ | ✅ |
| `ollama:bge-m3` | (1024,) | ❌ | n/a **measured** |

### Registry rules

1. **Selection is explicit.** `S4F_AI_EMBEDDING_PROVIDER` must name a provider with a real adapter.
   Unknown or unsupported ⇒ boot-fatal. *(Implemented.)*
2. **No silent fallback, ever.** `build_embedding_adapter` raises rather than substituting a mock or
   another provider. *(Implemented; 10 tests.)*
3. **Capability is checked, not assumed.** Startup asserts the configured dimension is in
   `supported_dimensions` and that the model exists at the provider. *(Partly implemented — the
   probe is Gemini-shaped; move it onto the adapter interface.)*
4. **Space compatibility gates activation**, per TASK 2.
5. **Health is per-provider and evidence-based.** Recorded traffic outranks probes.
   *(Implemented.)*
6. **Quota is observed, never inferred.** Only provider-reported figures are published; a provider
   that reports nothing yields `None`, not an estimate. *(Implemented.)*

### Adding a provider — the whole checklist

```
1. Implement the adapter                  (~40 lines; EmbeddingProvider port)
2. Declare its EmbeddingCapability        (data)
3. Add it to SUPPORTED_EMBEDDING_PROVIDERS
4. Add its capability probe               (adapter method)
5. Build a new KB version in its space    (never mutate an existing one)
6. Validate, then activate atomically
```

Unchanged: LangGraph, retrieval, chunking, prompting, the API, the frontend, and every existing KB
version.

### Multi-space storage — the one open design decision

Today one column and one index mean **one live embedding space**. To hold two spaces at once (e.g. a
1536 primary plus a 1024 local fallback), the options are:

| Option | Change | Trade-off |
|--------|--------|-----------|
| **A. Stay 1536-only** | none | Simplest; excludes bge-m3 and Voyage |
| **B. Second column** `vector_1024` + own HNSW index | additive DDL | Two spaces live; storage and index cost per space |
| **C. Table per space** `embeddings_<space_id>` | new tables, routed by `space_id` | Cleanest isolation; most plumbing |

**Recommendation: A now, B only if a sovereign local fallback becomes a business requirement.**
Option A keeps vendor independence at the cost of one adapter class, which is the cheapest form of
independence available and requires no schema change at all.
