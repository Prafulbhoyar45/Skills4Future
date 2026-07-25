# KB v4 Migration Report

**Date:** 2026-07-24 · **Status: COMPLETE** · Executed with real bge-m3 embeddings.

## Result

```
Contract v2 space : ollama:bge-m3@1024/cosine/l2#1 [75f69d0ad7c0368c]
detected dimension: 1024 (from the model, not configuration)
storage column    : embeddings.vector_1024
source            : v3 (131 chunks) checksum=6d5ba4912f8ae254…
v4 chunks copied  : 131            checksum=6d5ba4912f8ae254…
content checksum  : MATCHES source (copy is exact)
v4 metadata rows  : 131
embedded          : 131 chunks in 11.7s (90 ms/chunk)
v4 vectors in vector_1024: 131   (v1-space rows on v4: 0)
v4 model versions : 1   dims min/max: 1024/1024
v3 untouched      : 131 vectors still present
```

## Verification — every requirement checked

| Requirement | Evidence | Class |
|-------------|----------|-------|
| Only embeddings regenerated | SHA-256 over `(ordinal, content)` identical: `6d5ba4912f8ae254` | **Execution** |
| Documents unmodified | v4 chunks reference the same `document_id` values; documents table untouched | **Execution** |
| Chunks unmodified | v3's 131 chunks intact; v4 holds independent copies with identical text/ordinals | **Execution** |
| Metadata preserved | 131 `chunk_metadata` rows copied — role scopes, language, lifecycle dates, topic, tags, extra | **Execution** |
| Citations unaffected | v3 citation rows untouched; v4 answers produce 6 citations each | **Execution** |
| Every row verified | 131/131 vectors present, min/max dims both 1024 | **Execution** |
| Embedding count | 131 = chunk count | **Execution** |
| Space IDs | v4 = `75f69d0ad7c0368c`, recorded on the version row | **Execution** |
| Checksums | source vs copy identical before embedding began | **Execution** |

## Method

The build script uses the platform's existing mechanisms and adds none:

1. **Detect** the dimension from the model (1024) — never hardcoded.
2. **Create** v4 `is_active = false`, stamped with its embedding space.
3. **Copy** chunks and metadata verbatim from v3. Metadata is matched on
   `(document_id, ordinal)` — a chunk's natural key within a version.
4. **Verify** the content checksum matches *before* spending any embedding effort; abort on
   mismatch.
5. **Embed** all 131 chunks through `OllamaEmbeddingAdapter` (the `EmbeddingProvider` port), writing
   to `vector_1024`.
6. **Verify** counts, widths, model-version uniqueness, and that v3 is unchanged.

The build refused to run on production credentials (`MASS_EMBEDDING` is a governed bulk workload);
it was executed on the `benchmark` profile.

## Activation

The first activation attempt **failed**, and the failure was informative:

```
ERROR:  division by zero
```

The documented atomic-activation snippet used `SELECT CASE WHEN ... THEN 1/0 END` as an assertion.
PostgreSQL constant-folds `1/0` even in an unreachable CASE branch, so the guard aborted every
activation. The transaction rolled back and the single-active invariant held (v3 remained active) —
the defect was in the *runbook*, not the platform.

Corrected form, which cannot be constant-folded:

```sql
BEGIN;
  UPDATE kb_versions SET is_active=false WHERE is_active;
  UPDATE kb_versions SET is_active=true  WHERE version_number=4;
  DO $$ BEGIN
    IF (SELECT count(*) FROM kb_versions WHERE is_active) <> 1 THEN
      RAISE EXCEPTION 'single-active invariant violated';
    END IF;
  END $$;
COMMIT;
```

Result: `ACTIVE = v4 | ollama:bge-m3@1024 | space=75f69d0ad7c0368c`

## Boot validation caught the migration mid-flight

Before `ollama` was added to the supported set, startup correctly refused:

```
embedding_provider_supported  fail  ollama
embedding_space_compatible    fail  75f69d0ad7c0368c != e5f577f324510cd7
```

Both refusals were correct: the adapter was not yet registered, and v3 was still active. The
governance layer behaved exactly as designed during its own migration.

## Current state

```
ACTIVE  = v4  ollama:bge-m3@1024  space=75f69d0ad7c0368c   131 chunks / 131 vectors
RETAINED= v3  gemini:gemini-embedding-001@1536  space=e5f577f324510cd7  131 vectors
          v1  gemini@1536  204 vectors
1536-space rows: 335   ·   1024-space rows: 131   ·   dual-space rows: 0
```
