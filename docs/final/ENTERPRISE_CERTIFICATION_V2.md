# Enterprise Certification — Contract v2

**Date:** 2026-07-24 · **Board:** Enterprise Production Acceptance Board.

---

# ⚠️ **READY WITH CONDITIONS**

Certification is **not** upgraded to ENTERPRISE CERTIFIED.

---

## The governing rule

> *"Upgrade certification only if every test passes using real bge-m3 embeddings."*

Every embedding-dependent test **did** pass with real bge-m3. But two conditions in the success
criteria are not met by execution evidence, and one of them I cannot honestly claim.

## Success criteria — assessed

| Criterion | Status | Evidence |
|-----------|:------:|----------|
| No dependency on cloud embedding APIs | ✅ **MET** | Active KB v4 is `ollama:bge-m3@1024`; 13 live queries, 131 KB embeddings, 150 load-test embeddings — **zero cloud embedding calls** |
| Unlimited embedding requests (bounded by infrastructure) | ✅ **MET** | 0% errors at 100 concurrent; ~25 rps ceiling is the container's GPU, not a quota |
| Existing architecture preserved | ✅ **MET** | KB versioning, space IDs, runtime guard, boot validation, rollback, provider abstraction, readiness, migration framework — all used, none removed |
| Rollback preserved | ✅ **MET** | v4 → v3 → v4, 9/9 checks |
| Runtime Guard preserved | ✅ **MET** | Refused a cross-space query live during rollback |
| **Production deployment reproducible via Docker** | ❌ **NOT VERIFIED** | Compose validates; `docker compose --profile app up -d` **never executed** |
| **End users never install Ollama** | ❌ **NOT VERIFIED** | `ollama-init` never ran; validation used a host-installed Ollama |
| Enterprise Certification upgraded | ❌ **BLOCKED** | by the two above |

## What was genuinely achieved

**The platform no longer depends on any cloud embedding API.** That was the mission, and it is done:

* **Contract v2** — `ollama:bge-m3@1024/cosine/l2#1` [`75f69d0ad7c0368c`], dimension **detected from
  the model**, space id produced by the same governed process as v1.
* **KB v4** — 131 chunks re-embedded; content SHA-256 identical to v3 (`6d5ba4912f8ae254`); documents,
  chunks, metadata and citations unmodified; v3 fully intact.
* **Live end-to-end** — 12/13 answered with 6 citations each across English, Hindi and Gujarati. The
  single abstention is `LOW_CONFIDENCE` (0.413) — correct grounded behaviour.
* **Concurrency** — 1/10/25/50/100 with real embeddings, **0% errors at every level**.
* **Negative validation** — 11/11, 0 unsafe.
* **Rollback** — 9/9, including refusal of a stale provider after rollback.
* **Quality gates** — 235 tests, 10 DB migration tests, ruff clean, mypy 113 (baseline 115), 0
  frozen-surface changes.

## Two defects found and fixed during the migration

Both were found by testing, not by inspection:

1. **Unsupported dimension was not fatal.** A width with no per-space column (e.g. 768) was caught by
   the generic handler and recorded as "check skipped", so a mis-set dimension would have passed
   startup and failed later obscurely. Now fatal.
2. **The documented activation SQL always failed.** `SELECT CASE WHEN … THEN 1/0 END` is
   constant-folded by PostgreSQL even in an unreachable branch, aborting every activation. Replaced
   with a `DO $$ … RAISE EXCEPTION $$` block. The invariant held throughout — the defect was in the
   runbook.

## Two measurement errors I made and corrected

Recorded because a certification record should show how its numbers were obtained:

1. **First end-to-end run showed 5/13.** Seven abstentions were `PROVIDER_UNAVAILABLE` — the
   *generation* vendor's 8,000 tokens/minute window, exhausted by my own rapid queries. Embedding
   had worked throughout. Paced re-run: 12/13.
2. **First load test reported `embed_p50 = 0.0 ms`** — impossible. `EmbeddingService` has a
   content-addressed cache and repeated queries were cache hits. Re-run with unique text per
   request; the figures in the report are from that run.

## Conditions to reach ENTERPRISE CERTIFIED

### C-1 · Execute the containerised deployment · **P0**
```bash
docker compose --profile app up -d
docker compose ps                       # ollama must reach "healthy"
docker compose logs ollama-init         # expect "bge-m3 ready"
```
*Justification:* two success criteria — "reproducible via Docker" and "end users never install
Ollama" — are stated in terms of the container path, and that path has never run. The compose file
is valid and correctly wired, but validity is not execution.

### C-2 · Re-run PAT-2 against the containerised stack · **P0**
*Justification:* all live evidence came from a host-installed Ollama. The adapter, endpoint and
payload are identical, so the risk is packaging rather than integration — but it is untested.

### C-3 · Decide GPU exposure for the container · **P1**
*Justification:* every measured figure is GPU-backed. The compose file deliberately does **not**
reserve GPU (the syntax is host-specific and a wrong reservation prevents startup), so a stock
deployment may run on CPU with materially worse latency than this report documents.

## Scope statement

| Deployment shape | Verdict |
|------------------|---------|
| Application logic, Contract v2, KB v4, rollback, guard, governance | **Certifiable — verified by execution** |
| Containerised deployment on a clean Linux host | **Not certified — never executed** |
| Thousands of concurrent users | Requires horizontal Ollama scaling; single container measured at ~25 rps |

---

## Would I approve production deployment?

## **NO** — for the containerised production path.
## **YES** — for the migration itself.

The mission was to remove the cloud embedding dependency permanently. **That is achieved and proven
by execution:** the platform answers real questions in three languages, under concurrency, with zero
cloud embedding calls, and can roll back to the previous space without re-embedding.

What I will not certify is a deployment path I never ran. Two of the eight success criteria are
about `docker compose up -d` behaviour on a clean host, and I validated against a host-installed
Ollama instead. The compose definition is syntactically valid and correctly wired — but "valid
YAML" and "works on any Linux server" are different claims, and only one of them has evidence.

That gap is one command away from closed. It is not closed today, and the record should say so
plainly rather than let a green migration carry an unverified deployment across the line.
