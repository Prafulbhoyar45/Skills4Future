# Backup Policy (D-5)

**Date:** 2026-07-24

## Why this exists

Recovery previously depended on an operator remembering to run `pg_dump`. During Deployment
Qualification that manual dump was the **only** reason KB v4 survived a teardown. The knowledge base
cannot be reconstituted from the repository (see `BOOTSTRAP_GUIDE.md` — a bootstrap produces a
*different* corpus), so **backups are the sole recovery path for the deployed knowledge base.**

## Schedule

| Setting | Default | Variable |
|---------|---------|----------|
| Interval | 24 h | `BACKUP_INTERVAL_SECONDS` |
| Retention | 14 days | `BACKUP_RETENTION_DAYS` |
| Destination | `backups` volume | — |
| Format | `pg_dump -Fc` (custom, compressed) | — |

Run by the `backup` service (`profiles: app, backup`), `restart: unless-stopped`.

## Integrity validation — at creation, not at recovery

Every archive is validated with `pg_restore -l` immediately after it is written. A dump that cannot
be listed is deleted rather than retained, and a failed `pg_dump` has its partial file removed.

*This was a defect found and fixed during implementation:* a failed dump previously left a
**zero-byte** file that looked like a backup until the day it was needed.

## Verified operation

```
backup loop: every 86400s, retaining 14 days, into /backups
2026-07-24T17:35:13Z backup OK /backups/s4f_20260724T173513Z.dump 3483760 bytes
MANIFEST: 20260724T173513Z /backups/s4f_20260724T173513Z.dump 3483760
```

## Retention

Archives older than `BACKUP_RETENTION_DAYS` are removed, **except the newest**, which is never
deleted regardless of age — so a long-idle system cannot retain zero backups.

## RPO / RTO — measured

| Metric | Value |
|--------|-------|
| Backup size | 3.3 MB (full KB, both embedding spaces) |
| RPO | ≤ 24 h at the default interval |
| RTO | seconds to restore + verification |
| Re-embed if no backup | ~12 s for 131 chunks — but content would be lost |

## Gaps — not yet closed

| Gap | Severity |
|-----|:--------:|
| **Backups live in a local Docker volume; no off-host copy** | **HIGH** |
| No encryption at rest | MEDIUM |
| **Restore never exercised via `ops/restore.sh`** | **HIGH** |
| No restore rehearsal in CI | MEDIUM |
| No PITR / WAL archiving | MEDIUM |

Copy the `backups` volume off-host as part of your existing infrastructure backup regime; the
in-volume schedule is not a substitute for off-site storage.
