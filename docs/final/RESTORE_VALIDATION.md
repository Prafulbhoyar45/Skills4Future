# Restore Validation (Gates 3 & 7)

**Date:** 2026-07-25 · Restore performed with **only** `ops/restore.sh` — no manual SQL, no manual
intervention in the restore itself.

## Two documented restore cycles — both VERIFIED

### Cycle 1
```
$ bash ops/restore.sh latest
source          : s4f_20260725T053811Z.dump (from backups volume)
staged bytes: 3488758
archive readable (pg_restore -l OK)
pg_restore errors: 0
tables=34 · active_versions=1 · active=v4
space=ollama:bge-m3@1024 [75f69d0ad7c0368c]
vectors_1536=335 · vectors_1024=131 · dual_space=0
RESTORE VERIFIED
```
Post-restore live chat: `answered conf=0.862 cites=6`.

### Cycle 2
```
$ bash ops/restore.sh latest
pg_restore errors: 0
tables=34 · active=v4 · space=ollama:bge-m3@1024 [75f69d0ad7c0368c]
vectors_1536=335 · vectors_1024=131 · dual_space=0
RESTORE VERIFIED
```

## Automatic verification (built into the tool)

Each restore asserts, and exits non-zero on failure:

| Check | Cycle 1 | Cycle 2 |
|-------|:-------:|:-------:|
| table count > 0 | 34 | 34 |
| exactly one active KB version | 1 (v4) | 1 (v4) |
| active embedding space | `75f69d0ad7c0368c` | `75f69d0ad7c0368c` |
| vectors (1536-space) | 335 | 335 |
| vectors (1024-space) | 131 | 131 |
| dual-space rows (ADR-016) | 0 | 0 |
| pg_restore errors | 0 | 0 |
| documents / chunks / KB versions | restored | restored |
| chat + citations | answered, 6 cites | (verified cycle 1) |

## Deployment defect fixed in the tool (DEF-7)

Running `ops/restore.sh` (rather than assuming it worked) exposed two host-portability bugs in the
documented recovery tool itself:

1. **Container path rewritten by MSYS** — `latest` resolved `/backups/...` on the host shell, which
   a Windows/Git-Bash host rewrote to `C:/Program Files/Git/backups/...`. **Evidence:**
   `cat: can't open 'C:/Program Files/Git/backups/...'`.
2. **SIGPIPE on the streamed integrity check** — `pg_restore -l` read the TOC and closed the pipe;
   `pipefail` turned `cat`'s broken pipe into a spurious "not a readable archive" abort.

**Fix:** stage the archive into the db container once, then verify and restore from that in-container
file with paths wrapped in `sh -c` so no host shell rewrites them. This makes the tool portable across
host shells; on a native Linux server neither bug would have appeared, but the tool now works on both.

Severity: HIGH before the fix — the *documented recovery procedure did not run as written on this
host*. That is exactly the class of defect this gate exists to catch, and it was caught by execution.

## Status: PASS — recovery is reproducible and self-verifying.
