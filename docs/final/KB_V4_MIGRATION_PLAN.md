# KB v4 Migration Plan

**Date:** 2026-07-24 · **Plan only — not executed.** No embeddings regenerated, no runtime changed.
Covers TASK 5 (plan) and TASK 6 (effort).

## Target

```
KB v3  ── gemini:gemini-embedding-001 @1536 ── 131 chunks ── ACTIVE, immutable
KB v4  ── openai:text-embedding-3-small @1536 ── 131 chunks ── built, validated, then activated
```

`text-embedding-3-small` is **natively 1536** — no truncation, and critically **the same dimension
as v3**, so both live in one column and one HNSW index. That single property is what makes the
migration zero-downtime and the rollback instant.

## Why this is low-risk: the pattern already runs in production

```
 version_number | is_active |     embed_model_version     | dims | count
              1 | f         | gemini:gemini-embedding-001 | 1536 |   204
              3 | t         | gemini:gemini-embedding-001 | 1536 |   131
```

Two KB versions, 335 vectors, one table, one index, retrieval scoped by `kb_version_id`. v4 adds a
third. `uq_embeddings_chunk_id_embed_model_version` already allows one chunk to carry vectors from
several models simultaneously — this migration uses machinery that is already load-bearing.

## TASK 6 — Effort, measured

| Quantity | Value | Source |
|----------|------:|--------|
| Documents | **35** | measured |
| Chunks to embed | **131** | measured |
| Corpus size | **114,554 chars ≈ 28,639 tokens** | measured |
| Embedding API calls | **131** (or **9** batched at 16) | derived |
| Embedding cost | **$0.00057** | 28,639 tok × $0.02/M |
| Wall-clock (embedding) | **~25–60 s** | measured: bge-m3 did 131 in 21.8 s locally |
| Storage added | **~800 KB** vectors + index | 131 × 1536 × 4 B ≈ 805 KB; `embeddings` is 4,504 kB for 335 rows |
| DB growth | **+39%** on a 4.5 MB table | derived |
| Validation (295-question benchmark) | 295 calls ≈ $0.0001, ~5 min | measured harness exists |
| **Engineering effort** | **~1–2 days** | adapter + capability + validation + cutover |
| **Total infrastructure cost** | **< $0.01** | measured |

Cost and duration are negligible. **The risk is entirely in correctness, not in effort** — which is
why the plan spends its weight on validation gates rather than on execution mechanics.

## Phases

### Phase 0 — Prerequisites (no production impact)

- [ ] Provision an **OpenAI credential on the `production` profile**, and a **separate key on the `benchmark` profile** (`CREDENTIAL_ISOLATION_GUIDE.md`) — the outage was caused by evaluation work spending the serving quota.
- [ ] Implement `OpenAIEmbeddingAdapter` (~40 lines, `EmbeddingProvider` port), asserting `dimensions=1536` explicitly on every call.
- [ ] Add `openai` to `SUPPORTED_EMBEDDING_PROVIDERS` and declare its `EmbeddingCapability`.
- [ ] Add its capability probe (quota-free model list) behind the adapter interface.
- [ ] Apply the additive `kb_versions` embedding-space columns and backfill (`VECTOR_SPACE_GOVERNANCE.md`).
- [ ] Unit tests: dimension assertion, failure classification, no silent fallback.

**Gate 0:** full suite green; `S4F_AI_EMBEDDING_PROVIDER` still `gemini`; production untouched.

### Phase 1 — Build KB v4 (offline, inactive)

- [ ] Create `kb_versions` row v4, `is_active = false`, stamped with the v4 `embedding_space_id`.
- [ ] Copy the v3 **chunk set unchanged** — identical text, identical ordinals, identical metadata. Chunking is frozen; re-chunking would confound the comparison.
- [ ] Embed all 131 chunks with `text-embedding-3-small`, `embed_model_version = openai:text-embedding-3-small`.
- [ ] Assert: 131 embeddings, every `vector_dims = 1536`, every norm ≈ 1.0, zero nulls.

**Gate 1:** v4 complete and internally consistent. **v3 untouched and still active.** Verify:
```sql
SELECT version_number, is_active, count(*) FROM kb_versions v
JOIN chunks c ON c.kb_version_id=v.id JOIN embeddings e ON e.chunk_id=c.id GROUP BY 1,2;
-- expect v1:204(f)  v3:131(t)  v4:131(f)
```

### Phase 2 — Validate v4 against v3 (offline, no user traffic)

Run the **existing** 295-question benchmark against v4 with `kb_version_id` pinned — retrieval only,
no generation, no user impact.

| Gate | Threshold | Rationale |
|------|-----------|-----------|
| acc@1 | **≥ v3 − 2 pts** | No material ranking regression |
| acc@3 | **≥ v3 − 2 pts** | |
| Grounding-gate pass rate | **≥ v3** | A drop means new abstentions |
| Mean top-1 score separation | **≥ 0.01** | bge-m3 measured +0.0002 on one question — fragile ranking is a real, observed failure mode |
| Five required questions | correct source in top-3 | TASK 7 |
| Multilingual EN/HI/GU | above grounding threshold | product requirement |
| Broken/hallucinated citations | **0** | invariant |

**Gate 2 — the decision point.** If v4 fails any threshold, stop and reconsider the provider
(`text-embedding-3-large` is the reserve). **Nothing has changed for users at this point.**

> A note on comparing fairly: v3's baseline must be re-measured **at the same time**, not taken from
> an older report, so both sides see the same corpus and the same harness.

### Phase 3 — Atomic cutover

See `ZERO_DOWNTIME_MIGRATION.md`. In one transaction: deactivate v3, activate v4, switch
`S4F_AI_EMBEDDING_PROVIDER` to `openai`, restart. Boot validation independently verifies the runtime
space matches the active KB and refuses to start on mismatch.

### Phase 4 — Observation

- [ ] Watch `ai.query.completed` for abstention rate and `retrieval_ms`.
- [ ] Watch readiness: `embedding_provider` must be UP with real traffic evidence.
- [ ] Hold v3 for **≥30 days** before considering removal.

## Requirements compliance

| Requirement | How it is met |
|-------------|---------------|
| No mixed vector spaces | Retrieval always scopes to one `kb_version_id`; `space_id` gates activation |
| No in-place re-embedding | v4 is new rows; no `UPDATE` on any existing embedding |
| No mutation of KB v3 | v3 rows are inserted-once and only its `is_active` flag changes |
| Rebuild into KB v4 | Phase 1 |
| Run validation | Phase 2, seven gates |
| Atomic switch | Single transaction, Phase 3 |
| Rollback possible | v3 vectors remain; reactivation is one statement |

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|:----------:|:------:|------------|
| v4 ranks worse than v3 | Medium | High | Gate 2 blocks cutover; no user exposure |
| Weak score separation | Medium | Medium | Explicit separation gate (learned from bge-m3's +0.0002) |
| Provider outage during build | Low | Low | Build is offline; retry freely |
| OpenAI quota exhaustion | Low | High | Paid tier; benchmark isolated to its own credential |
| Rollback needed post-cutover | Low | Medium | v3 intact; flag flip + restart |
| Someone re-chunks "while we're in there" | Medium | High | Chunking is frozen — copy the chunk set verbatim |

## Explicitly out of scope

Re-chunking · prompt changes · retrieval changes · LangGraph changes · API or frontend changes ·
knowledge content changes. This migration changes **the embedding space and nothing else**, so any
measured difference is attributable to the embedder alone.
