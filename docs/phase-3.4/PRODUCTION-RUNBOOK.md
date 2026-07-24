# Production Runbook — Steps 3–6 (Pipeline, Publication, Verification, Evaluation)

The end-to-end recipe to populate and publish **KB v1.0 (ACTIVE)** and verify serving. Every command
drives existing services — no code changes. Prerequisites: [DEPLOYMENT-GUIDE](DEPLOYMENT-GUIDE.md) done
(DB stack installed, migrations applied, providers configured, vault wired).

## Step 3 — Execute the knowledge pipeline

```bash
cd server
export OUT=/var/lib/s4f/ingestion-store
python -m app.ingestion.cli crawl    --root https://skills4future.in/ --output "$OUT"   # ~13.5s, 22 fetched
python -m app.ingestion.cli register --output "$OUT"    # DocumentRegistrationService (16 docs, dedup)
python -m app.ingestion.cli approve  --output "$OUT"     # ApprovalService (draft→approved)
python -m app.ingestion.cli embed    --output "$OUT"     # chunk + EmbeddingService → vectors
python -m app.ingestion.cli index    --output "$OUT"     # IndexManager ANALYZE
python -m app.ingestion.cli verify   --output "$OUT"     # integrity: orphans/dims/counts
python -m app.ingestion.cli publish  --output "$OUT"     # activate KB v1.0, archive prior (immutable)
```

Resumable/idempotent: any stage resumes from `$OUT/_loader/website_skills4future.in.json`. Re-running
`embed` after completion must add 0 new vectors.

## Step 4 — Publication verification (record actuals; do not invent)

`verify`/`publish` MUST confirm and you MUST record:

| Check | Expected | Recorded |
|-------|----------|----------|
| Documents | 16 | ___ |
| Chunks | ~190 (chunk 1000 / overlap 150) | ___ |
| Embeddings | == chunks | ___ |
| Vectors (pgvector rows) | == embeddings | ___ |
| Orphan chunks / orphan vectors | 0 / 0 | ___ |
| Embedding dimension | 1536 | ___ |
| Active version | KB v1.0 `is_active=true` | ___ |
| Archived previous | all prior `is_active=false` | ___ |

Reference corpus: [KB-v1.0-manifest.json](../phase-3.3/KB-v1.0-manifest.json) (16 real documents).

## Step 5 — Production verification (serving)

```bash
# health
curl -fsS https://‹api›/health && curl -fsS https://‹api›/health/ready
# retrieval + citation + grounded answer (authenticated as a student role)
curl -fsS -H "Authorization: Bearer ‹student-jwt›" https://‹api›/v1/chat \
     -d '{"message":"Who is eligible for the Foundation course?"}'
#   expect: grounded answer + citation to /faqs ; confidence ≥ threshold
# abstention (question the site does not answer)
curl ... -d '{"message":"What is the exact 2027 tuition fee in USD?"}'   # expect: abstain, no fabricated figure
# role-scoped: same query as different roles → responses respect role_scopes
# multilingual: ask in Hindi → answer language matches policy, citations preserved
```
Confirm: citations present, grounded-or-abstain honored, no hallucination, answers come from the
published KB version. Record pass/fail per check in the [GO-LIVE-REPORT](GO-LIVE-REPORT.md).

## Step 6 — Evaluation (existing gates; record all metrics)

```bash
# Prereq: author golden-s4f-v1 bound to real KB v1.0 doc_ids (see RETRIEVAL-EVALUATION-REPORT §3)
python -m evaluation.harness.runner --dataset golden-s4f-v1 --kb-version 1.0 \
    --out evaluation/reports/kb-v1.0-golden.json
python -m evaluation.harness.runner --dataset regression/v1 --kb-version 1.0 \
    --out evaluation/reports/kb-v1.0-regression.json
python -m evaluation.harness.release_gate evaluation/reports/kb-v1.0-golden.json   # exits nonzero on miss
```

Gate thresholds (gate-v1, ratify OI-3 first): grounded ≥0.90, citation precision ≥0.90 / recall ≥0.80,
hallucination ≤0.01, abstention precision ≥0.90 / recall ≥0.95, faithfulness ≥0.90, p95 ≤6000ms.
**Record measured values verbatim** in the Go-Live Report — do not invent.

## Rollback (any step)
Publication rollback = re-publish the prior `kb_version_id` (flag flip, immutable). See
[BACKUP-RESTORE-GUIDE](BACKUP-RESTORE-GUIDE.md) for DB/knowledge/vector recovery.

## Success
`crawl→register→approve→embed→index→verify→publish` yields **KB v1.0 ACTIVE**; the unchanged AI
Runtime serves grounded, cited answers and abstains appropriately; gates pass. Go-live approved via
[GO-LIVE-CHECKLIST](GO-LIVE-CHECKLIST.md).
