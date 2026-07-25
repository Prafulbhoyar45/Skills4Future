# Disaster Recovery Qualification (Gate 7)

**Date:** 2026-07-25 · Only documented operations. No manual SQL. No undocumented commands.

## Flow executed

| Step | Operation | Result |
|------|-----------|--------|
| 1 | Backup exists in `backups` volume (scheduled service + safety dump) | 3.3 MB, `pg_restore -l` OK |
| 2 | `ops/restore.sh latest` (cycle 1) | **RESTORE VERIFIED** |
| 3 | Live chat on restored KB | answered, conf 0.862, 6 citations |
| 4 | `ops/restore.sh latest` (cycle 2) | **RESTORE VERIFIED** |

Full restore output and the per-cycle verification matrix are in `RESTORE_VALIDATION.md`.

## What "verified" means here — not just "ran without error"

The previous cycle's finding was that a restore could *appear* to run yet restore nothing. This
qualification proves the opposite by asserting the recovered invariants automatically:

* 34 tables (schema fully present)
* exactly one active KB version (C-1 single-active invariant intact)
* the active embedding space id present and correct (ADR-015)
* both embedding spaces' vector counts (335 @1536, 131 @1024) (ADR-016)
* zero rows occupying two spaces (ADR-016 CHECK constraint intact)
* zero pg_restore errors
* the platform then answers a real question with citations

## Recovery is the KB's only path

A clean deployment produces a *different* (PDF-sourced, narrower) KB than the production website
corpus (see BOOTSTRAP_EXECUTION_REPORT). So for the deployed knowledge base, **backup+restore is the
sole recovery path** — which is precisely why the restore tool had to be proven to work, not assumed.
It is now proven, twice.

## Residual gaps (unchanged from BACKUP_POLICY; not certification blockers)

| Gap | Severity |
|-----|:--------:|
| Backups are single-copy, local to a Docker volume; no off-host copy | HIGH (operational) |
| No encryption at rest | MEDIUM |
| No PITR / WAL archiving | MEDIUM |

These are operational hardening items for the deploying organisation, not deployment defects in the
platform.

## Status: PASS — disaster recovery verified twice, with automatic invariant checks.
