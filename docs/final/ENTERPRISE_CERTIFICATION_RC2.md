# Enterprise Certification — RC2

**Date:** 2026-07-24 · **Board:** Chief Release Engineer / Enterprise DevOps Architect.

---

# ⚠️ **READY WITH CONDITIONS**

Certification is **not** upgraded.

---

## Certification policy applied literally

> *"Upgrade certification ONLY if all statements below are supported by execution evidence. Do not
> upgrade certification if any statement lacks execution evidence."*

| # | Required statement | Evidence | Verdict |
|---|--------------------|----------|:-------:|
| 1 | Clean deployment succeeds | Deployed against an **existing** DB volume, not from nothing | ❌ **NOT VERIFIED** |
| 2 | **Alembic runs automatically** | `migrate-1 INFO [alembic.runtime.migration] …` → `Exited (0)`; backend gated on `service_completed_successfully` | ✅ |
| 3 | KB bootstraps correctly | Implemented + wiring resolves; **never executed** | ❌ **NOT VERIFIED** |
| 4 | Ollama automatically provisions bge-m3 | `bge-m3 ready`, `Exited (0)`; `ollama list` shows the model in-container | ✅ |
| 5 | **Credentials supplied through documented process** | missing → `BootValidationError … no API credential configured`; present → `Application startup complete` | ✅ |
| 6 | **Health checks pass** | `/api/v1/health/ready` → `overall=up`, 6/6 components | ✅ |
| 7 | **Live multilingual chat succeeds** | in-container: `en 0.883/6`, `hi 0.498/6`, `gu 0.539/6` citations | ✅ |
| 8 | Rollback succeeds | Not exercised on the containerised stack this cycle | ❌ **NOT VERIFIED** |
| 9 | Disaster recovery succeeds twice | `ops/restore.sh` never executed; 0 of 2 cycles | ❌ **NOT VERIFIED** |
| 10 | **Scheduled backup mechanism exists** | `backup OK … 3483760 bytes` + `MANIFEST` entry | ✅ |
| 11 | Restore verification passes | Verification logic written, never run | ❌ **NOT VERIFIED** |
| 12 | Production deployment is reproducible | Not demonstrated from nothing | ❌ **NOT VERIFIED** |

**6 of 12 verified. 6 lack execution evidence.** The policy admits no discretion.

## Findings status

| ID | Finding | Status |
|----|---------|:------:|
| **D-1** | No Alembic migration on fresh deployment | ✅ **CLOSED — verified** |
| **D-2** | Clean clone has no knowledge base | ⚙️ **IMPLEMENTED, NOT VERIFIED** |
| **D-3** | Credential handling | ✅ **CLOSED — verified both directions** |
| **D-4** | Host port conflicts | ✅ **CLOSED — verified** |
| **D-5** | Disaster recovery | ⚙️ **PARTIAL — backup verified, restore NOT VERIFIED** |
| **F-1** | `POSTGRES_PASSWORD` change vs initialised volume | 📋 **Operations** — documented |

Full Issue / Root Cause / Evidence / Implementation / Verification / Regression / Residual Risk
detail for each is in `FINAL_DEPLOYMENT_QUALIFICATION.md`.

## What this sprint genuinely achieved

Three deployment defects are closed with hard evidence, and the two most consequential are worth
naming:

* **Migration is now impossible to skip.** `service_completed_successfully` means a failed migration
  leaves the backend unstarted — the platform can no longer serve against an empty or partial schema.
* **The credential story is now correct rather than convenient.** No key was embedded, no validation
  weakened; the failure is loud, named, and documented, and the success path is proven.
* **Backups exist, are validated at creation, and are scheduled** — replacing "an operator remembers
  to run pg_dump", which was the *only* reason KB v4 survived the previous teardown.

And the platform now demonstrably runs **entirely containerised**: boot validation passing on live
self-hosted embeddings (`embedding_capability pass dim 1024`), readiness `up` on 6/6 components, and
live English/Hindi/Gujarati answers with 6 citations each — all from inside the container.

## Two defects I introduced and fixed in this sprint

Recorded because a certification record should show its own error rate:

1. **Backup left a zero-byte file on failure** — an archive that looks like a backup until the day it
   is needed. Observed: `0 /backups/s4f_20260724T173400Z.dump`. The failure path now deletes it.
2. **`.env.example` default `POSTGRES_PASSWORD` did not match the existing volume**, breaking the
   backup service with `password authentication failed`. Corrected, and the underlying PostgreSQL
   behaviour documented as F-1.

## Conditions to reach ENTERPRISE CERTIFIED

1. **Execute the KB bootstrap** and confirm `BOOTSTRAP OK` with `vectors == chunks`. *(P0 — D-2)*
2. **Rehearse `ops/restore.sh` twice**, confirming automatic verification passes each time. *(P0 — D-5)*
3. **Perform a full destroy-and-redeploy from nothing**, including the frontend. *(P0 — statements 1, 12)*
4. **Exercise rollback on the containerised stack.** *(P0 — statement 8)*
5. **Re-run concurrency on this deployment**; existing figures are host-run. *(P1)*
6. **Establish an off-host copy of the `backups` volume.** *(P1 — currently backups are single-copy and local)*

None requires code. All are verification.

## Residual risk — ranked

| Risk | Severity | Note |
|------|:--------:|------|
| Restore never rehearsed | **HIGH** | Backups are the KB's only recovery path, and the path is unproven |
| Bootstrap never executed | **HIGH** | And it will produce a corpus **different** from the benchmarked one |
| Backups are single-copy, local, unencrypted | **HIGH** | Volume loss = knowledge loss |
| Full clean deploy unproven | MEDIUM | Individual stages verified; the whole chain from nothing is not |
| Frontend unverified after the port fix | MEDIUM | — |
| Containerised concurrency unmeasured | MEDIUM | — |

---

## Would I approve production deployment?

## **NO**

Three facts, execution-backed:

1. **The restore path has never been run.** `ops/restore.sh` is written and its verification logic is
   sound, but a backup that has never been restored through its documented procedure is a hypothesis
   — and backups are the **only** way to recover this platform's knowledge base.
2. **The knowledge bootstrap has never been executed**, and when it is, it will produce a corpus
   drawn from 10 committed PDFs rather than the website crawl that every quality benchmark in this
   programme was measured against. That is a knowledge-coverage decision the Board has not yet taken.
3. **A full clean deployment from nothing was not demonstrated.** Every stage was verified
   individually; the chain end-to-end was not.

What I *would* say plainly: the platform itself is in good shape. It runs fully containerised on
self-hosted embeddings, answers in three languages with citations, refuses to start when
misconfigured, and now migrates and backs itself up automatically. The remaining work is not
engineering — it is six verification exercises, none of which requires touching code.
