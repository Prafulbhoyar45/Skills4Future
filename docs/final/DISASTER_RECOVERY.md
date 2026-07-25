# Disaster Recovery (D-5)

**Date:** 2026-07-24

## Recovery procedure

```bash
ops/restore.sh latest                 # newest archive in the backups volume
ops/restore.sh /path/to/backup.dump   # a specific archive
```

The script performs, in order:

1. **Integrity check first** — `pg_restore -l` against the archive **before** touching the database.
   A working database is never destroyed for an archive that turns out to be unreadable.
2. **Restore over stdin** — `docker exec -i ... pg_restore < archive`.
3. **Automatic verification** — table count, exactly one active KB version, the active embedding
   space, per-space vector counts, and zero dual-space rows.
4. **Non-zero exit** if any invariant fails.

## Why stdin and not `docker cp`

A real defect found during qualification. From MSYS/Git-Bash, `docker cp` had its container-side
path rewritten to a host path:

```
pg_restore: error: could not open input file
  "C:/Users/ADMIN/AppData/Local/Temp/restore.dump": No such file or directory
```

`pg_restore` reported **1 error** and produced **0 tables** — a restore that appears to run and
silently restores nothing. Streaming over stdin removes container-path translation entirely.

**Always verify a restore by counting tables, never by the absence of a visible error.**

## Verified recovery from total data loss

Performed during the previous qualification cycle after an unplanned full teardown of the data tier:

```
restore errors: 0
tables=34
ACTIVE v4 | ollama:bge-m3@1024 | space=75f69d0ad7c0368c
1536-space=335  1024-space=131

answered conf=0.886 cites=6  <- What is Skills4Future?
answered conf=0.561 cites=6  <- સ્કિલ્સ4ફ્યુચર શું છે?
```

Both embedding spaces survived; the active version and its recorded `embedding_space_id` survived;
the platform served real questions afterwards.

## What each restore verifies automatically

| Check | Invariant |
|-------|-----------|
| Table count | > 0 |
| Active KB versions | **exactly 1** (ADR-015 single-active invariant) |
| Active embedding space | provider:model@dim [space_id] reported |
| Vector counts per space | 1536-space and 1024-space reported separately |
| Dual-space rows | **0** (ADR-016 — a row occupies exactly one space) |
| Runtime health | operator confirms `/api/v1/health/ready` → `up` |

## The model tier recovers itself

The `ollama_models` volume was destroyed during qualification and `ollama-init` re-pulled bge-m3
without operator action (`bge-m3 ready`, `Exited (0)`). **The model tier is self-healing; the data
tier is not.**

## ⚠️ Status

**`ops/restore.sh` has NOT been executed, and the two required restore cycles were NOT performed.**
The recovery evidence above came from a manual `pg_restore` in the previous cycle — the same
operations the script automates, but not the script itself.

**Residual risk: HIGH.** A backup that has never been restored through its documented procedure is a
hypothesis. Two rehearsed restore cycles are a precondition for certification.
