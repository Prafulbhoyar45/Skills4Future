# Bootstrap Execution Report (Gate 2)

**Date:** 2026-07-25 · **The bootstrap was EXECUTED, not merely verified to exist.**

## Result

```
── verification ──
  active version : v1
  embedding space: ollama:bge-m3@1024 [75f69d0ad7c0368c]
  chunks         : 60
  vectors        : 60
  BOOTSTRAP OK
```

Executed against a clean, freshly-migrated PostgreSQL database using only committed source
knowledge (`server/knowledge_sources`) and the self-hosted Ollama service. No cloud embedding API,
no committed vectors, no dump, no `.knowledge-store`.

## Measurements

| Metric | Value |
|--------|------:|
| Documents approved | **8** |
| Chunks | **60** |
| Embeddings | **60** (1 per chunk) |
| Storage column | `vector_1024` (60) · `vector` (0) |
| Embedding model | `ollama:bge-m3` |
| Embedding space id | **`75f69d0ad7c0368c`** |
| Wall time (crawl→publish) | ~35 s |

The bootstrapped `space_id` is **identical** to the production KB v4's, which proves the bootstrap
produces a KB the runtime guard will serve without modification.

## The bootstrapped KB answers live

Through the unmodified orchestrator, real bge-m3 embeddings, no substitution:

```
answered conf=0.884 cites=6  <- What is Skills4Future?
answered conf=0.803 cites=6  <- What is the Student Development Program?
```

## Coverage: PDF corpus vs website corpus — reported, not silently substituted

The brief requires this comparison explicitly. **The two corpora are different and it must not be
hidden.**

| | Bootstrap (committed PDFs) | Production (website crawl) |
|---|---|---|
| Documents | **8** | 27 |
| Chunks | **60** | 131 |
| Vectors | **60** | 131 |
| Source | 10 committed PDFs (2 quarantined/duplicate → 8 approved) | live `skills4future.in` crawl |
| Embedding space | `ollama:bge-m3@1024` `[75f69d0ad7c0368c]` | identical |

**Coverage after bootstrap is ~46% of the website corpus by chunk count (60 vs 131).** The PDF set
covers the core programme documents (overview, partners, FDP, SDP, internships 1 & 3, capstone,
impact) but omits pages present only on the website (e.g. registration, eligibility, additional
internship cohorts).

**A brand-new deployment CAN produce a servable KB from source knowledge alone (this is proven),
but its coverage is narrower than the website-crawl KB.** If full website coverage is required, the
alternative documented path is `crawl --source website`, which needs network access to the live
site. This is a knowledge-coverage decision for the Board, presented rather than decided.

## Deployment defects found and fixed during execution

Running the bootstrap (rather than assuming it worked) surfaced four genuine defects. Each fix is
minimal and none touches architecture, retrieval, LangGraph, prompts or the vector-store design.

### DEF-1 · `bootstrap_kb.sh` absent from the built image · **Deployment**
The image was built before the script existed. **Root cause:** stale image; the `development`
target's `COPY . .` includes it on rebuild. **Evidence:**
`bash: /app/scripts/bootstrap_kb.sh: No such file or directory`. **Fix:** none needed beyond the
mandated Gate-1 rebuild; confirmed present after rebuild.

### DEF-2 · Server image lacks `pypdf` · **Deployment**
The bootstrap ingests PDFs via `PdfConnector`, which needs the `ingestion-pdf` extra; the image
installed only `.[dev]`. **Evidence:**
`ImportError: PdfConnector requires the 'ingestion-pdf' extra`. **Fix:** Dockerfile `development`
target now installs `.[dev,ingestion-pdf]`. Verified: `pypdf 6.14.2 present in image`.

### DEF-3 · Loader stages defaulted to the website connector · **Deployment (script)**
`register/approve/embed/index/publish` inherited the default `website` connector-id, looking for a
manifest the `--source pdf` crawl never wrote. **Evidence:**
`missing document_manifest.json at website_skills4future.in/...`. **Fix:** `bootstrap_kb.sh` passes
`--source pdf --input knowledge_sources` to every stage.

### DEF-4 · Loader embed path wrote to the 1536 column · **Application (minimal, latent)**
`EmbeddingService.embed_and_build` hard-coded `vector=vector`, so bge-m3's 1024-dim vectors were
rejected by the 1536-dim column. **Root cause:** ADR-016 added read-side routing
(`vector_column_for` in `VectorStore`) but the **write-side** loader path was never updated; the
earlier KB v4 was built by a custom script using raw SQL, so this ORM path was never exercised at
1024-dim — the defect was latent. **Evidence:**
`sqlalchemy ... ValueError: expected 1536 dimensions, not 1024`. **Fix:** route to the per-space
column by width — `Embedding(**{vector_column_for(len(vector)): vector})` — mirroring the existing
read side. Also fixed the loader's verification sampler (`func.coalesce(vector, vector_1024)`), which
silently skipped the dimension check for Contract v2. **Not architecture:** this is the write-side
counterpart of an existing, ratified design (ADR-016); no new design was introduced.

### DEF-5 · Publish path left ADR-015 space columns NULL · **Application (minimal, latent)**
The published version recorded no embedding space, so the runtime guard would reject it. **Root
cause:** the ADR-015 columns were added after the ingestion publish path was written; only the
custom KB-build script populated them. **Evidence:** `embedding space: None:None@None [None]` on the
first successful bootstrap. **Fix:** `PublicationLoader.publish` now stamps
provider/model/dimension/metric/normalization/space_id, **derived from the stored vectors** so it
cannot disagree with them. Verified: `space=75f69d0ad7c0368c` recorded, and the KB answers live.

## Regression

`235 passed, 14 skipped`; `ruff` clean. DEF-4 and DEF-5 are application changes; both are covered by
the full suite plus this end-to-end bootstrap execution.

## Status

**Gate 2: PASS — executed, measured, coverage reported.** Five deployment defects (three deployment,
two minimal latent-application) found and fixed by running the bootstrap rather than assuming it.
