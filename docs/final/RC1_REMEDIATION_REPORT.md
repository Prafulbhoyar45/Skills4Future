# RC1 Remediation Report

**Date:** 2026-07-24 · Every figure below is execution output from this remediation run. No result is fabricated; unresolved items are stated as unresolved.

## Summary

| RC1 finding | Severity | Status | Verification |
|-------------|:--------:|:------:|--------------|
| **C-1** No version control | Critical | ✅ **RESOLVED** | repo initialised, baseline commit `f2f7e74`, **944 files** tracked, tag `v1.0.0-rc2`, secrets excluded |
| **C-2** Schema not reproducible | Critical | ✅ **RESOLVED** | clean DB → `alembic upgrade head` → **34 tables** + HNSW index; 5 automated tests |
| **H-1** Weak default JWT secret ungated | High | ✅ **RESOLVED** | fail-fast validator; **6 tests** |
| **H-2** Prompt-injection placeholder | High | ⚠️ **PARTIALLY RESOLVED** | configurable rule layer, **20 tests**; **not wired into the request path** (deliberate — see below) |
| **H-3** Semantic duplicate ingestion | High | ⚠️ **PARTIALLY RESOLVED** | prevention implemented + **7 tests** + live guard blocks **9/9**; **pre-existing duplicates remain indexed** |
| **H-4** Mislabelled `internship_2_v1.pdf` | High | ✅ **RESOLVED** | quarantined (retained, not deleted); **5 tests**; image-only PDF still excluded, no OCR |
| **H-5** Failing tests / coverage below gate | High | ✅ **RESOLVED** | backend **134 passed, 0 failed**; coverage **70.19% ≥ 70% gate**; frontend **13/13**, **0 TS errors** |

## Test position: before → after

| Metric | RC1 | **RC2** |
|--------|:---:|:-------:|
| Backend tests | 83 passed, **3 failed, 2 errors** | **134 passed, 0 failed, 0 errors** |
| Backend coverage | **41.57%** (gate FAIL) | **70.19%** (gate PASS) |
| Frontend tests | 11 passed, **2 failed** | **13 passed, 0 failed** |
| TypeScript errors | **3** | **0** |

## Root causes fixed (not merely silenced)

1. **`ComponentHealth` not exported** from `app.health` though it is part of `HealthReport`'s public surface — a genuine packaging defect. Fixed additively (backward compatible).
2. **Prompt-version drift** — tests hard-coded `1.0.0` while production shipped `1.1.0`. Tests now bind to `GraphConfig.prompt_version`, so this class of drift cannot recur.
3. **Readiness test stub signature mismatch** — production calls `check_readiness(include_database=True)`; the stub accepted no arguments.
4. **A safety test never executed** — `test_provider_outage_falls_back_then_abstains` requested a non-existent `db_session` fixture. It needs no database; it now runs and passes, so grounded-or-abstain under provider outage is genuinely covered.
5. **Frontend RBAC regression (real product defect).** `tests/sidebar.test.tsx` was failing for a legitimate reason: the rebuilt sidebar had **no navigation and no role awareness**, so the existing `/admin` route was **unreachable for administrators**. Role-aware navigation was restored (admin entry rendered only for administrators; the API remains the authorization authority).

## Deliberately NOT done (constraint-respecting)

- **The injection detector was not activated in the chat request path.** It was exported but never invoked before this work, and enabling enforcement changes runtime answering behaviour — explicitly out of scope ("preserve existing behavior"). The layer is now configurable and tested, ready to be switched on under a separate authorisation.
- **Pre-existing duplicate documents were not purged from the live index.** See `KNOWLEDGE_DEDUPLICATION_REPORT.md`: the deletion is blocked by foreign keys from `citations` (answer history). Removing them safely requires republishing a clean KB version in a maintenance window.

## Files changed

Application: `app/health/__init__.py` (additive export) · `app/config/settings.py` (production validator) ·
`app/ai/guardrails/injection.py` (configurable layer) · `app/ingestion/loader/near_duplicates.py` (new) ·
`app/ingestion/loader/registration.py` (near-dup guard, default-on, revertible via flag) ·
`app/ingestion/connectors/pdf/__init__.py` (quarantine exclusion) ·
`migrations/versions/*_baseline_schema_all_tables.py` (new) ·
`client/components/layout/Sidebar.tsx` (RBAC nav restored) · `client/types/*.d.ts` (new) · `client/eslint.config.mjs`.

Tests added: production secret hygiene, schema reproducibility, injection guardrail, near-duplicate
detection, PDF quarantine/exclusions.

**No public API, database schema, retrieval pipeline, LangGraph flow, embedding model or prompt was changed.**
