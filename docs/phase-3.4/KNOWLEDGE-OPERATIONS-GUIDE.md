# Knowledge Operations Guide (Step 9)

How knowledge is kept current, approved, versioned, and rolled back in production. Uses existing
services + CLI — no new implementation.

## 1. Scheduled crawl (CronJob)
Run the ingestion pipeline on a schedule (e.g. weekly) as a Job using the same image:
```bash
python -m app.ingestion.cli crawl --root https://skills4future.in/ --output "$OUT"
python -m app.ingestion.cli register --output "$OUT"   # dedup + change detection built in
```
Domain-scoped, robots-respecting, excludes login/registration/student-data.

## 2. Incremental sync & change detection
The loader's `detect_changes` compares manifest checksums to the last published state and classifies
**new / changed / unchanged / deleted**. Only new+changed documents are re-chunked/re-embedded
(`to_process`); unchanged vectors are never regenerated (verified in Phase 3.3: unchanged → 0
to_process). Deterministic normalization means an unchanged page yields an identical checksum.

## 3. Automatic re-index
After `embed`, run `index` (IndexManager ANALYZE) so the HNSW index reflects new vectors, then
`verify`. This is part of the pipeline and can run unattended up to the approval gate.

## 4. Manual approval workflow
`approve` transitions documents draft→review→approved via ApprovalService. Production policy:
**require a human approver** for content changes before `publish` (the publish gate refuses
unapproved documents). Approvals are audited (actor + timestamp).

## 5. Version lifecycle & publish
`publish` creates/activates a new **immutable** KB version and archives the prior one (only `is_active`
flips). The AI Runtime always serves the active version; answers cite the version in effect.

## 6. Rollback
Re-publish a prior `kb_version_id` to re-activate it (flag flip; no content mutation). Use for bad
content or a failed post-publish eval.

## 7. Knowledge retention
Retain the last **N** published versions (policy-defined) for rollback/audit; archive older versions'
blobs to cold object storage per retention policy. Audit records are immutable and retained per
compliance. Never hard-delete a version referenced by audit history.

## 8. Guardrails
- `publish` is gated (all approved + chunks==embeddings + verification OK) — never bypass.
- Redundant near-duplicates (e.g. internship batch pages, KB-DUP-01) may be tuned via the near-dup
  threshold; changes take effect on the next crawl, versioned like any other change.
