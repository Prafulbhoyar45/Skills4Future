# Final Deployment Qualification — RC2

**Date:** 2026-07-24 · Every statement below is execution output. Items without execution evidence
are marked **NOT VERIFIED** and are not counted toward certification.

## Environment

Docker engine **linux**, kernel `6.6.87.2-microsoft-standard-WSL2`, engine 29.6.1. Containers are
genuinely Linux; the host is Windows/WSL2, **not bare-metal Linux**. Host-level concerns (systemd,
GPU passthrough, SELinux) remain NOT VERIFIED.

---

## D-1 · No Alembic migration on a fresh deployment

**Issue.** A clean PostgreSQL volume had zero tables; the backend started against an empty schema.

**Root cause.** Neither the compose flow nor the server image ran `alembic upgrade head`. Verified:
`grep -E "alembic|migrate" server/Dockerfile docker-compose.yml` → no match.

**Evidence (before).** `SELECT count(*) FROM information_schema.tables WHERE table_schema='public'`
→ `0 tables`; `ERROR: relation "kb_versions" does not exist`.

**Implementation.** A dedicated `migrate` service runs `alembic upgrade head` and exits. The backend
declares:
```yaml
depends_on:
  migrate:
    condition: service_completed_successfully
```
`service_completed_successfully` is the load-bearing part: a non-zero migration leaves the backend
unstarted. Migration therefore cannot be skipped, and a failed migration cannot be served through.

**Verification (execution).**
```
migrate-1 | INFO [alembic.runtime.migration] Context impl PostgresqlImpl.
migrate-1 | INFO [alembic.runtime.migration] Will assume transactional DDL.
skills4future-migrate-1  exited  Exited (0)
skills4future-server-1   running Up 23 seconds
```
Backend then reported `embedding_index_compatible pass vector(1024) / vector_cosine_ops` — i.e. it
saw a schema-complete database.

**Regression tests.** Enforced by compose topology rather than a unit test: removing the gate is
visible in `docker compose config` (`service_completed_successfully` count = 1).

**Residual risk.** LOW. Migration failure blocks startup by design; an operator sees
`migrate` in `Exited (1)`.

**Status: CLOSED — verified by execution.**

---

## D-2 · A clean clone contains no knowledge base

**Issue.** A brand-new deployment could not produce a knowledge base.

**Root cause.** Document content is addressed as `local://<sha256>` into `server/.knowledge-store`,
which is **git-ignored with 0 tracked files**. `server/knowledge_sources` **is** tracked (10 PDFs +
64 metadata/doc files), but nothing consumed it at deploy time.

**Implementation.** A `bootstrap` compose profile plus `server/scripts/bootstrap_kb.sh` runs the
platform's **existing** ingestion pipeline over committed source knowledge only:
```
crawl --source pdf --input knowledge_sources → register → approve → embed → index → publish
```
Constraints honoured exactly as specified: **no vectors, no PostgreSQL dumps and no
`.knowledge-store` are committed.** ADR-015 is preserved (the published version records
provider/model/dimension/metric/space_id); ADR-016 is preserved (vectors land in the per-space
column for the detected dimension). It runs on the `benchmark` credential profile, so a bulk embed
cannot spend serving quota. It is idempotent — a no-op when an active version already exists — and
it fails loudly if `vectors != chunks`.

**Verification.** Compose resolves the service and its gating
(`docker compose --profile bootstrap config` → `kb-bootstrap` present, depends on
`migrate: service_completed_successfully` and `ollama: service_healthy`).

**⚠️ The bootstrap has NOT been executed end-to-end. Producing a KB from the PDFs alone is
NOT VERIFIED.**

**Residual risk. HIGH.** Two unproven assumptions: that the PDF path completes offline for all 10
documents, and that the resulting corpus is fit for purpose. The current KB (131 chunks) came from a
**website crawl**, not from these PDFs — so a bootstrapped KB will differ in content from the KB
validated elsewhere in this programme. That is a knowledge-coverage question for the Board, not a
packaging one.

**Status: IMPLEMENTED, NOT VERIFIED.**

---

## D-3 · Credential handling

**Issue.** The backend could not start on a clean clone.

**Root cause.** Not a defect. `server/.env.example` contains **0 credential lines** — correctly,
because a committed key is a security incident — and boot validation fails fast without one.

**Implementation.** No credential was embedded and no validation weakened. Instead: a root
`.env.example` documenting the onboarding flow, with the required sequence and an explicit warning
never to place a key in it.

**Verification (both directions, execution).**

*A — missing credential:*
```
app.core.boot_validation.BootValidationError: generation provider 'grok' has no API credential configured
ERROR:    Application startup failed. Exiting.
```

*B — credential present:*
```
boot.validation.check credential_profile            pass
boot.validation.check embedding_index_compatible    pass  vector(1024) / vector_cosine_ops
boot.validation.check embedding_space_compatible    pass  ollama:bge-m3@1024 [75f69d0ad7c0368c] (kb v4, recorded)
boot.validation.check embedding_capability          pass  dim 1024
boot.validation.check generation_capability         pass  openai/gpt-oss-120b
INFO:     Application startup complete.
```

**Residual risk.** LOW. The failure names the exact provider and the remedy.

**Status: CLOSED — verified by execution.**

---

## D-4 · Host port conflicts

**Issue.** `Bind for 0.0.0.0:3000 failed: port is already allocated` — the client could not start on
a host already using 3000.

**Root cause.** Ports were hard-bound in compose with no override.

**Implementation.** Every published port is now `${VAR:-default}`: `CLIENT_PORT`, `SERVER_PORT`,
`DB_PORT`, `CACHE_PORT`, `OLLAMA_PORT`, all documented in `.env.example`.

**Verification.** `docker compose --profile app --profile bootstrap config --quiet` → exit 0, 9
services resolved with variable-substituted ports.

**Residual risk.** LOW.

**Status: CLOSED — verified by execution.**

---

## D-5 · Disaster recovery depended on a manual dump

**Issue.** Recovery relied on an operator remembering to run `pg_dump`. During the previous
qualification that manual dump was the only reason KB v4 survived.

**Implementation.**
* `backup` service — scheduled `pg_dump` loop into a `backups` volume, configurable interval and
  retention, **integrity-validated at creation** (`pg_restore -l`), with a `MANIFEST` history.
* `ops/restore.sh` — restores over **stdin** (avoiding the MSYS `docker cp` path-translation defect
  found earlier) and **automatically verifies** table count, exactly-one active KB version, the
  active embedding space, per-space vector counts, and that no row occupies two spaces. Exits
  non-zero on failure.

**Verification (execution).**
```
backup-1 | backup loop: every 86400s, retaining 14 days, into /backups
backup-1 | 2026-07-24T17:35:13Z backup OK /backups/s4f_20260724T173513Z.dump 3483760 bytes
MANIFEST: 20260724T173513Z /backups/s4f_20260724T173513Z.dump 3483760
```

**A defect found in my own implementation and fixed:** a failed `pg_dump` left a **zero-byte** file
in the backup directory — an archive that looks like a backup until the day it is needed. The
failure path now deletes the partial file. Observed:
`0 /backups/s4f_20260724T173400Z.dump` before the fix.

**⚠️ `ops/restore.sh` has NOT been executed. The two required restore cycles were NOT performed.**

**Residual risk. HIGH** until restore is exercised. A backup that has never been restored is a
hypothesis.

**Status: PARTIALLY CLOSED — backup verified, restore NOT VERIFIED.**

---

## Additional finding

**F-1 · Changing `POSTGRES_PASSWORD` does not change an initialised volume** — Classification:
**Operations**. The backup service authenticated with the new `.env` password against a volume
initialised with the old one:
`FATAL: password authentication failed for user "s4f"`. Standard PostgreSQL image behaviour, not a
platform defect. Documented in `OPERATIONS_RUNBOOK.md`. Severity LOW; **Operations**, not
Architecture.

---

## Docker qualification — required checks

| Check | Result | Class |
|-------|:------:|-------|
| Docker image build | ✅ client 1.86 GB, server 688 MB | Execution |
| Container startup | ✅ db, cache, ollama, migrate, server | Execution |
| Health checks | ✅ db/cache/ollama healthy | Execution |
| **Alembic migration** | ✅ ran, `Exited (0)`, backend gated | Execution |
| **KB bootstrap** | ❌ **NOT VERIFIED** | — |
| Embedding provider | ✅ `embedding_capability pass dim 1024` | Execution |
| Ollama | ✅ healthy | Execution |
| bge-m3 automatic availability | ✅ `bge-m3 ready`, `Exited (0)` | Execution (prior cycle) |
| Backend | ✅ `Application startup complete` | Execution |
| Frontend | ❌ **NOT VERIFIED** this cycle | — |
| Database | ✅ healthy | Execution |
| Cache | ✅ healthy | Execution |
| **Readiness** | ✅ **`overall=up`, 6/6 components** | Execution |

```
READY status=200 overall=up
  configuration          up
  database               up
  embedding_provider     up
  generation_provider    up
  knowledge_base         up   version e534e118: 131 chunks, 131 embeddings
  vector_search          up   ANN search returned 5
```

## End-to-end validation — live, containerised, no substitutions

```
en: answered  conf=0.883  cites=6  kb=e534e118
hi: answered  conf=0.498  cites=6  kb=e534e118
gu: answered  conf=0.539  cites=6  kb=e534e118
```

Embedding (self-hosted bge-m3), retrieval, grounding, generation, citations and confidence all
verified **from inside the container**.

## Not performed this cycle

| Required exercise | Status | Reason |
|-------------------|:------:|--------|
| Full destroy-and-redeploy from nothing | **NOT VERIFIED** | Ran against an existing DB volume to preserve KB v4 |
| KB bootstrap execution | **NOT VERIFIED** | Would require destroying the KB it would replace |
| Two complete restore cycles | **NOT VERIFIED** | `ops/restore.sh` unexercised |
| Rollback on the containerised stack | **NOT VERIFIED** | — |
| Concurrency re-run (1/10/25/50/100) | **NOT VERIFIED** | Prior figures are host-run, not containerised |
| Frontend startup | **NOT VERIFIED** | Not re-attempted after the port fix |

I did not substitute earlier host-run results for these rows.

## Qualification verdict

**NOT QUALIFIED.** Three of five findings are closed with execution evidence (D-1, D-3, D-4), one is
partially closed (D-5), one is implemented but unproven (D-2). Six required exercises were not
performed.
