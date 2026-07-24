# Operational Validation Report — Phase 3.3

**Date:** 2026-07-22 · **Source:** https://skills4future.in/ · **Connector:** website:skills4future.in v3.1.0

This report covers Steps 6, 7, and 8 (operational, stress, observability) — the parts executable
without a database — plus the production defect surfaced by operating the platform.

---

## 1. Defect surfaced by operation — S4F-EXTRACT-01 (production-blocking, FIXED)

Operating the *existing* connector against the *real* site is exactly what exposed a defect that the
Phase 3.1 synthetic-fixture tests could not: the first live crawl fetched 22 pages and produced
**0 valid documents** (`documents: 0, invalid: 22`, all "content too short (<120 chars)").

Root cause — two independent bugs in `connectors/website/parser.py`, both triggered only by
real-world markup:

| # | Bug | Evidence | Fix |
|---|-----|----------|-----|
| a | `_BOILERPLATE` regex matched keywords as **substrings**, so `ads?` matched "ad" inside `animate__animated` / `fadeInUp` (18 hits), and `header`/`menu` matched inside utility classes. Content wrappers were flagged boilerplate. | 29/155 class attrs falsely skipped on homepage | Match against **whole class/id tokens** (split on `-`/`_`/whitespace + camelCase); same keyword set. New skips: 11/155 (only real nav/header/footer/menu). |
| b | Skip-depth counter incremented on **HTML void elements** (`<img>`,`<input>`,`<br>`…) which have no end tag, so skipping the nav leaked (`_skip_depth` stuck at 20, max 31) and swallowed the rest of the page. | 25 void elements leaked in the header subtree → 0 blocks | Void tags no longer nest the skip counter. |

**Authorization & scope:** the "no modification" constraint was explicitly waived by the user for a
surgical, behavior-preserving hotfix (matching semantics only; keyword set unchanged). Post-fix:
homepage yields 26 content blocks; clean-markup regression passes; `arch_check` green. The fix is a
**Phase 3.1 parser hotfix**, tracked as **S4F-EXTRACT-01**.

Post-fix crawl: **16 valid documents** (22 fetched − 5 thin/form pages − 1 near-duplicate).

## 2. Step 6 — Operational validation (executed)

| Capability | Method | Result |
|-----------|--------|--------|
| **Duplicate detection** | Live crawl | `/internship5` flagged `near_duplicate`; 1 duplicate excluded from corpus ✅ |
| **Incremental updates** | `loader.incremental.detect_changes` on real manifest | prior==current → new=0 changed=0 unchanged=16 **to_process=0** (no needless re-embed) ✅ |
| | prior with 1 stale + 1 missing + 1 removed | new=1 changed=1 unchanged=14 deleted=1 **to_process=2** ✅ |
| **Checkpoint resume** | `CheckpointStore` save/load (real job id) | stage/kb/processed round-trip exact ✅ |
| **Immutable versioning** | Design (VersionManager/publish) | publish flips only `is_active`; prior versions archived — verified by code + Phase 3.2 tests; DB run pending ⏳ |
| **Publication rollback** | Design (publish gate + archive) | re-activate prior version = flag flip; DB run pending ⏳ |

## 3. Step 7 — Stress & determinism (executed where offline-capable)

| Scenario | Result |
|----------|--------|
| **Determinism** — two independent full crawls | **16/16 identical `normalized_checksum`; 0 differing URLs** ✅ |
| **Repeat crawl** (idempotent store) | re-crawl overwrites content-addressed bundles; same manifest ✅ |
| **Incremental crawl** | change-set correctly bounds re-processing to new+changed ✅ |
| Large crawl (500-page cap, depth 3) | site is ~22 reachable public pages; cap not hit; full public surface covered ✅ |
| Resume after interruption / multiple publish cycles | checkpoint verified; publish-cycle idempotency covered by Phase 3.2 DB test — pending live DB ⏳ |

## 4. Step 8 — Observability (captured)

| Metric | Value |
|--------|-------|
| Crawl duration | ~13.5 s (07:54:56.687 → 07:55:10.195 UTC) |
| Pages fetched / extracted / normalized | 22 / 22 / 22 |
| Validated / invalid / duplicates | 16 / 5 / 1 |
| Retries / transport errors | 0 / 0 |
| Warnings | 1 (near-duplicate) |
| Job id | job-ed43f6a6fff7 |
| Registration / embedding throughput / vectors-per-sec / pipeline duration | **PENDING** (loader stages need DB+provider) |

## 5. Rejected pages (5) — correct behavior, not errors

`/impact-stories`, `/regional-showcase` (thin galleries) and `/advanced-student-registration`,
`/foundation-student-registration`, `/fdp-registration/batch_code` (registration **forms**). Form
subtrees are correctly stripped as boilerplate, leaving no knowledge content → rejected as too-short.
This aligns with the exclusion policy (no login/registration/personal-data content in the KB).

## 6. Verdict

Offline-executable operational and stress properties: **PASS**. DB/provider-dependent properties
(publish activation, rollback, embed throughput, publish-cycle idempotency): **PENDING EXECUTION** via
[RUNBOOK.md](RUNBOOK.md). No fabricated metrics.
