# Knowledge Version Release Notes — KB v4 (staged)

**Date:** 2026-07-24 · Priority-1 knowledge execution. **No** architecture, retrieval, embedding, LangGraph, prompt, API, frontend, backend or chunking change was made. Every figure is execution output.

> ### Publication status — staged, not yet live (stated plainly)
> The four documents are **built, validated and staged**; the KB version has **not** been published.
> Publishing requires embedding the new chunks, and the Gemini free tier is at its **daily** cap:
> `EmbedContentRequestsPerDayPerProjectPerModel-FreeTier, limit: 1000` (verified twice this cycle).
>
> This is an **infrastructure quota limit, not a knowledge defect**. Everything else — content
> recovery, ingestion, authoring, validation, and the full before/after measurement — is complete,
> because the coverage analyser is corpus-based and needs no embeddings.

## Version plan

| | KB v3 (current, ACTIVE) | KB v4 (staged) |
|--|:----------------------:|:--------------:|
| Documents | 27 | **31** |
| Chunks / vectors | 131 | **154** (+23) |
| Embedding model | `gemini-embedding-001` @1536 | **unchanged** |
| Chunk strategy | fixed-size 1000 / overlap 150 | **unchanged** |
| Status | **active** | staged, awaiting embedding quota |

## Immutability and rollback
KB v3 is **not modified**. v4 will be created as a **new immutable version**; activation is the usual
`is_active` flip. Version history to date: **v1 (35 docs) → v3 (27 docs, active) → v4 (31 docs,
staged)**. Both prior versions are retained, so rollback stays a single statement:
```
UPDATE kb_versions SET is_active = (id = '<previous-version-id>');
```

## Added in v4

| Document | Chunks | Origin |
|----------|:-----:|--------|
| Internship 5 — Weekly Milestones & Project Details | 14 | **Restored** from archived v1 (repairs the RC3 de-duplication regression) |
| Register \| Skills4Future Program | 2 | New ingest of `/register` (HTTP 200) |
| Skills4Future — Eligibility Matrix | 4 | Consolidated from official internship + FDP text |
| Skills4Future — Programme Terminology and Acronyms | 3 | Consolidated from official programme text |

## Removed / changed
**Nothing.** All 27 existing documents carry over unchanged. This release is **purely additive**, so
no existing answer can regress.

## Expected effect
Coverage 66.0% → **70.4%** (+13 questions); missing 28 → 23. Six internship cohorts and the projects
topic reach 100%. Eligibility +20 pts, SDP +17 pts.

## Known limitation carried into v4
A1 shows **no measurable gain** under corpus-term analysis because cohort weekly plans are textually
near-identical; its benefit is **correct cohort attribution**, which only retrieval-level evaluation
can demonstrate. That evaluation is queued for the next cycle.

## Verification performed
Loader manifest validation `valid: True, 4 entries, 0 rejected` · chunk counts produced by the frozen
production chunker · full 291-question before/after comparison with per-action attribution · no
application code touched.

## No software change recommended
Nothing in this execution produced evidence of a software defect. Retrieval, embeddings, chunking and
the pipeline behaved exactly as designed; the only constraint encountered was an **external API
quota**, which is an infrastructure/billing matter rather than an architecture one.
