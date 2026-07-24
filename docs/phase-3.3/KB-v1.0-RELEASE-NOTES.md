# Knowledge Base v1.0 — Release Notes

**Version:** 1.0 · **Source:** https://skills4future.in/ · **Date:** 2026-07-22
**Content status:** FINALIZED & VERIFIED · **Activation status:** pending vector publish in a DB+provider environment (see [RUNBOOK](RUNBOOK.md))

## Contents
- **16 knowledge documents** from the public Skills4Future site (Edunet Foundation × Shell).
- **22,133 words / 155,413 chars**, 100% English, 244 headings, 24 tables — clean Markdown, zero HTML leakage.
- Coverage: program overview (homepage), about-program (structure & hours), FAQs (eligibility), FDP
  (faculty development), contact, program-partners, capstone stories, gallery, and 9 internship/batch pages.
- Content-root checksum: `ebdd833cbbbcb7f4…` (deterministic across independent crawls).

## Provenance
- Crawl job `job-ed43f6a6fff7`, connector `website:skills4future.in` v3.1.0, robots-respecting, domain-scoped.
- Excluded by policy: login/registration/student-data/authenticated pages (5 thin/form pages rejected, 1 near-duplicate removed).
- Every document checksum-verified; consumed by the Phase 3.2 loader `manifest_reader` with 0 rejects.

## Known items
- **KB-DUP-01** (low): internship batch pages are highly redundant; consider near-dup tuning/canonicalization.
- Vectorization plan: fixed-size chunks (1000/150), embedding dim 1536 → ~190 projected chunks/vectors (actuals on embed).

## Dependency note
- Ships behind Phase 3.1 hotfix **S4F-EXTRACT-01** (parser: whole-token boilerplate matching + HTML void-tag skip fix), without which the live site yielded 0 documents.
