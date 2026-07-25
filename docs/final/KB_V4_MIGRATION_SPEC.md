# KB v4 Migration Specification

**Date:** 2026-07-24 · Executable specification. **Not executed** — no embeddings regenerated, no
provider activated. Covers TASK 3.

## Transition

```
KB v3   gemini:gemini-embedding-001@1536/cosine/l2#1  [e5f577f324510cd7]  131 chunks  ACTIVE
KB v4   openai:text-embedding-3-small@1536/cosine/l2#1 [3eb8dc66fbf404de] 131 chunks  → built, validated, activated
```

Both spaces are **1536/cosine**, so both live in `embeddings.vector` and share
`ix_embeddings_vector_hnsw`. That single property is what makes the cutover zero-downtime and the
rollback instant.

Alternative if validation rejects OpenAI: **Cohere `embed-v4.0` at 1536** — same procedure, only
`embedding_provider`/`embedding_model` differ.

## Preconditions

| # | Condition | Verify |
|---|-----------|--------|
| 1 | OpenAI key on the **production** profile | `S4F_AI_OPENAI_API_KEY` set |
| 2 | Separate key on the **benchmark** profile | `S4F_AI_BENCHMARK_*`; fingerprints differ |
| 3 | OpenAI adapter present | ✅ already implemented, not active |
| 4 | `openai` in `SUPPORTED_EMBEDDING_PROVIDERS` | ✅ already |
| 5 | KB versions carry embedding-space columns | ✅ migration `bee1511f3dc8` applied |
| 6 | v3 backup taken | `pg_dump` of the KB tables |

Items 3–5 are already satisfied, so procurement is genuinely the only blocker.

## Phase 1 — Build v4 offline (inactive)

```sql
INSERT INTO kb_versions (
    version_number, is_active, notes,
    embedding_provider, embedding_model, embedding_dimension,
    distance_metric, normalization, embedding_schema_version,
    embedding_space_id, embedding_created_at)
VALUES (4, false, 'ADR-015 embedding space migration: gemini -> openai',
        'openai', 'text-embedding-3-small', 1536,
        'cosine', 'l2', '1',
        '3eb8dc66fbf404de', now());
```

The `space_id` is not invented — it is the value `runtime_embedding_space()` computes when the
runtime is configured for OpenAI, verified in the procurement dry-run.

Then:

1. Copy v3's **chunk set verbatim** — same text, ordinals and metadata. Chunking is frozen;
   re-chunking would confound the comparison and make any quality delta unattributable.
2. Embed all 131 chunks with `text-embedding-3-small`, `embed_model_version = openai:text-embedding-3-small`.
3. Run the bulk build on the **benchmark/evaluation credential profile** — the loader now refuses
   `MASS_EMBEDDING` on production credentials (enforced, not advisory).

**Gate 1**

```sql
SELECT v.version_number, v.is_active, v.embedding_space_id,
       count(e.id), count(DISTINCT vector_dims(e.vector))
FROM kb_versions v JOIN chunks c ON c.kb_version_id = v.id
JOIN embeddings e ON e.chunk_id = c.id GROUP BY 1,2,3;
-- v3 | t | e5f577f324510cd7 | 131 | 1
-- v4 | f | 3eb8dc66fbf404de | 131 | 1
```

Every v4 vector must be 1536-wide and unit-norm. v3 must be untouched — compare its `embeddings`
md5 against the pre-migration value.

## Phase 2 — Validate v4 against v3 (offline)

Re-measure **both** versions with the same harness at the same time; never compare against a figure
from an older report.

| Gate | Threshold | Why |
|------|-----------|-----|
| acc@1 | ≥ v3 − 2 pts | no material ranking regression |
| acc@3 | ≥ v3 − 2 pts | |
| Grounding-gate pass rate | ≥ v3 | a drop means new abstentions |
| Mean top-1 separation | ≥ 0.01 | bge-m3 measured **+0.0002** on one question — fragile ranking is an observed failure mode, not a hypothetical |
| Five required questions | correct source in top-3 | |
| Multilingual EN/HI/GU | above grounding threshold | product requirement |
| Broken/hallucinated citations | 0 | invariant |

**Gate 2 is the decision point.** Failure ⇒ stop and reconsider the provider. Nothing has changed
for users at this stage.

## Phase 3 — Atomic activation

```sql
BEGIN;
  UPDATE kb_versions SET is_active = false WHERE is_active = true;
  UPDATE kb_versions SET is_active = true  WHERE version_number = 4;
  SELECT CASE WHEN (SELECT count(*) FROM kb_versions WHERE is_active) <> 1 THEN 1/0 END;
COMMIT;
```

```bash
# server/.env
S4F_AI_EMBEDDING_PROVIDER=openai
S4F_AI_EMBEDDING_MODEL=text-embedding-3-small
S4F_DB_EMBEDDING_DIMENSION=1536      # unchanged
S4F_DB_DISTANCE_METRIC=cosine        # unchanged
```

Between activation and restart, an old replica is configured for Gemini while v4 is active. **It
cannot serve cross-space results**: boot validation refuses to start such a replica, and the
per-query guard refuses in any process that survives. The protection is structural, not procedural.

## Phase 4 — Verify

```bash
python -m scripts.preflight_check                    # expect exit 0
curl -s localhost:8000/health/ready | jq '.status, .components[]'
```

Expect `embedding_space_compatible pass` with space `3eb8dc66fbf404de`, and the five required
questions answered with citations.

## Requirements compliance

| Requirement | Mechanism |
|-------------|-----------|
| No mixed vectors | One active version; retrieval scopes by `kb_version_id`; `space_id` gates activation |
| No mutation of v3 | v4 is new rows only; v3 changes only its `is_active` flag |
| Offline build | v4 is inactive and invisible to retrieval until activated |
| Validation | Phase 2, seven gates |
| Atomic activation | Single transaction |
| Rollback preserved | v3 vectors retained; see `ROLLBACK_GOVERNANCE.md` |

## Effort (measured)

| Item | Value |
|------|-------|
| Documents / chunks | 35 / 131 |
| Corpus | 114,554 chars ≈ 28,639 tokens |
| API calls | 131 (9 batched at 16) |
| Embedding cost | **$0.00057** |
| Storage added | ~800 KB |
| Wall clock | ~25–60 s build, ~5 min validation |
| Engineering | **~0.5–1 day** (adapter already implemented) |
