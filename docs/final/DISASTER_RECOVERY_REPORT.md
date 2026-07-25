# Disaster Recovery Report

**Date:** 2026-07-24 · Derived from an **actual** destroy-and-recover cycle performed during
Deployment Qualification, not a tabletop exercise.

## The event

Deployment Qualification required destroying every container and volume. That destroyed the live
knowledge base — **KB v4, 131 bge-m3 vectors, plus v1/v3's 335 Contract v1 vectors**. This section
records how recovery actually went, because it is the most honest disaster-recovery evidence
available: an unplanned total loss of the data tier.

## Timeline

| Step | Action | Result |
|------|--------|--------|
| 1 | `pg_dump -Fc` taken **before** any destructive step | 3.4 MB |
| 2 | `docker compose down -v` + `docker volume rm` | `db_data` and `ollama_models` destroyed; 0 volumes left |
| 3 | Clean redeploy | New empty volumes; **0 tables** |
| 4 | First restore attempt via `docker cp` | **FAILED** — see D-5 below |
| 5 | Restore via `docker exec -i … pg_restore < dump` | **0 errors** |
| 6 | Verification | 34 tables; ACTIVE v4; 335 + 131 vectors |
| 7 | Live serve test (containerised Ollama) | answered, 6 citations, EN and GU |

## Recovery evidence

```
restore errors: 0
tables=34
ACTIVE v4 | ollama:bge-m3@1024 | space=75f69d0ad7c0368c
1536-space=335  1024-space=131

answered conf=0.886 cites=6  <- What is Skills4Future?
answered conf=0.561 cites=6  <- સ્કિલ્સ4ફ્યુચર શું છે?
```

**Full recovery from total data-tier loss: achieved.** Both embedding spaces survived, the active
version and its recorded `embedding_space_id` survived, and the platform served real questions
afterwards from the containerised Ollama.

## D-5 · A recovery defect found by doing it

The documented restore path uses `docker cp`. Executed from an MSYS/Git-Bash shell it silently
mangles the container path:

```
pg_restore: error: could not open input file
  "C:/Users/ADMIN/AppData/Local/Temp/restore.dump": No such file or directory
```

MSYS rewrote the container-side `/tmp/restore.dump` into a Windows host path. The `pg_restore`
reported **1 error** and produced **0 tables** — a restore that appears to run and silently restores
nothing.

**Corrected, shell-agnostic form:**
```bash
docker exec -i skills4future-db-1 pg_restore -U s4f -d skills4future --no-owner < backup.dump
```
Streaming over stdin avoids container-path translation entirely. Severity: MEDIUM — it does not
corrupt data, but during a real incident it wastes time and can be mistaken for a corrupt backup.

**Always verify a restore by counting tables**, not by the absence of a visible error.

## What recovery depends on

| Dependency | Status |
|------------|--------|
| A `pg_dump` taken before the loss | **essential** — nothing else could have recovered the KB |
| Committed repository artifacts | **insufficient** — `.knowledge-store` is git-ignored (0 tracked files); no usable KB seed exists (D-2) |
| Re-running ingestion | would require the live source site and a full re-embed |

This is the sharp point: **the knowledge base is recoverable only from a database backup.** A clean
clone plus `docker compose up -d` produces an empty KB. Backups are therefore not a
belt-and-braces measure here — they are the *only* recovery path.

## RPO / RTO — measured

| Metric | Value | Note |
|--------|-------|------|
| Backup size | 3.4 MB | full KB, both embedding spaces |
| Restore time | seconds | 34 tables, 466 vectors |
| Re-embed time if no backup | ~12 s for 131 chunks | measured during the v4 build |
| **RPO** | = backup age | no automated backup schedule exists |
| **RTO** | minutes (restore) | vs. hours if the corpus had to be re-ingested from source |

## Gaps

| Gap | Severity |
|-----|:--------:|
| **No automated backup schedule** — the only reason recovery succeeded is that I took a manual dump | **HIGH** |
| No off-host backup storage; the dump lived in the host temp directory | HIGH |
| No restore rehearsal in CI | MEDIUM |
| Recovery runbook's `docker cp` step is shell-fragile (D-5) | MEDIUM |
| KB not reconstructible from the repository (D-2) | **HIGH** — makes backups the sole recovery path |

## Not tested

| Exercise | Status |
|----------|:------:|
| Container restart / provider restart / cold restart with a running backend | **NOT VERIFIED** — the backend never completed startup (D-3) |
| Ollama volume loss and model re-pull | **NOT VERIFIED** — `ollama_models` was destroyed and re-pulled successfully as part of the deploy, but not as an isolated recovery drill |
| Point-in-time recovery / WAL archiving | **NOT VERIFIED** — not configured |

The Ollama model volume did in fact recover automatically: it was destroyed and `ollama-init`
re-pulled bge-m3 without operator action. That is a genuine, if incidental, recovery result — the
**model** tier is self-healing; the **data** tier is not.
