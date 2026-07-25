# Production Certification — Final Review

**Date:** 2026-07-24 · **Board:** independent Enterprise Architecture Review Board ·
**Supersedes:** the RC1 certification of 2026-07-23 (RC1 withheld certification; all four of its
gates — source control, reproducible schema, green suite, coverage — are now **met**).
**Method:** every claim re-verified by execution. Nothing modified during this audit.

---

# CERTIFICATION DECISION

## ⚠️ **READY WITH CONDITIONS**

The architecture is acceptable. Specific production validations remain.

---

## Why not ENTERPRISE CERTIFIED

Four findings, each evidence-backed, block unconditional certification:

| | Finding | Evidence |
|---|---------|----------|
| 1 | Two KB versions can be active at once; both resolvers are non-deterministic | `ACTIVE COUNT AFTER SETTING TWO: 2`; `.first()` and `LIMIT 1` with no `ORDER BY` |
| 2 | The per-query enforcement path is untested production code | `space_guard.py` 44%, `check()` lines 87–114 uncovered; no test references it |
| 3 | The platform cannot answer a question today | live query → `abstained / NO_CONTEXT / 0 citations` |
| 4 | No evidence of behaviour above one concurrent request | no load harness exists; pool caps at 30 connections |

Findings 1 and 2 compound: the first makes cross-space serving reachable, the second means the code
meant to prevent it has never been exercised on its rejection path.

## Why not REJECTED

The architecture itself is sound, and this is supported by execution rather than opinion:

* **Provider independence is real** — OpenAI was selected by configuration alone, with no code
  change, and startup correctly refused because no matching KB exists.
* **The embedding-space abstraction is coherent** — SQL-backfilled and Python-computed `space_id`
  agree exactly (`e5f577f324510cd7`), so the two implementations cannot drift silently.
* **KB immutability is proven** — `embeddings` md5 identical before and after migration
  (`0ce486f5f5d6f288e7ff2da4be463898`, 335 rows).
* **Migration is reversible** — downgrade preserved all 335 vectors; re-upgrade restored the
  backfill idempotently.
* **The safety invariant held under real failure** — a two-provider outage produced abstentions, not
  fabricated answers or invented citations.
* **The freeze was respected** — `git status`: **0 files** changed under `client/` or
  `server/app/api/`.
* **Quality gates pass** — 226 tests, ruff clean at CI scope, mypy 113 against a 115 baseline
  (reduced, not suppressed), coverage 71.65% against a 70% gate.

None of the blocking findings requires redesign. Every one is a missing verification or a one-line
constraint.

## Conditions — the shortest sufficient list

Five items. Each is high-impact, evidence-backed, and demonstrably not already complete.

### C-1 · Make "exactly one active KB version" a database invariant — **P0**
```sql
CREATE UNIQUE INDEX uq_kb_versions_single_active ON kb_versions (is_active) WHERE is_active;
```
plus `ORDER BY version_number DESC` in `VectorStore._active_kb_version_id()` and
`space_repository.load_active_kb()`.
*Evidence it is missing:* two versions were set active successfully during this audit.
*Closes:* R-1, the only critical correctness exposure.

### C-2 · Test the space guard's rejection path — **P0**
Cover: mismatch raises · compatible passes · no active KB passes · DB error passes with warning ·
TTL cache honoured. Add the readiness `_embedding_space_problem` mismatch case.
*Evidence it is missing:* 44% coverage; zero test references.

### C-3 · Restore embedding capability and re-run the validation matrix without substitution — **P0**
Paid tier or the KB v4 migration; then re-run the five verification questions using the **real**
embedder.
*Evidence it is missing:* live query returns `abstained / NO_CONTEXT`.

### C-4 · Load test at target concurrency — **P0 for the stated scale**
Measure p95/p99 latency, error rate, pool saturation and provider rate-limit behaviour at the
intended concurrency. Size the connection pool from the result.
*Evidence it is missing:* no load harness anywhere in the repository.

### C-5 · Run DB-gated and E2E tests in CI — **P1**
Add a Postgres service with `S4F_RUN_DB_TESTS=true`; run Playwright.
*Evidence it is missing:* `ci.yml` runs bare `pytest`; 9 tests skip; E2E never runs.

**Not on this list, deliberately:** circuit breaker, HNSW scale tuning, 503-vs-500 status, readiness
probe latency, tenant scoping. All are real (see `REMAINING_RISKS.md`) but none blocks certification
at the current deployment shape, and adding them would make this list less actionable.

## Certification scope

| Deployment shape | Verdict |
|------------------|---------|
| Single-tenant, pilot / limited concurrency, embeddings restored | **Certifiable once C-1, C-2, C-3 are met** |
| Thousands of concurrent users | **Requires C-4** — no evidence exists at that scale |
| Multi-tenant | **Not certified** — active-version resolution ignores `tenant_id` (latent; 0 tenants today) |

---

# FINAL QUESTION

> Assume this platform will be deployed to thousands of concurrent enterprise users. Would you sign
> your name as the Chief Architect approving this deployment?

## **NO.**

Not because the architecture is wrong — it is good, and the evidence above says so — but because
three facts make the signature indefensible today:

1. **The system currently answers no questions.** `abstained / NO_CONTEXT` on a live query. I cannot
   certify a platform functional when its primary function does not execute.
2. **There is no evidence it has ever served two simultaneous requests.** The proposition is
   "thousands of concurrent users." Every measurement on file is single-request, against a
   30-connection pool. Signing would assert something nobody has measured.
3. **The mechanism guarding the highest-consequence failure has never been executed on its rejection
   path**, while a schema gap makes that exact failure reachable. Those two findings are individually
   moderate and jointly serious.

I would sign for a **single-tenant pilot at limited concurrency** once C-1, C-2 and C-3 are complete
— that scope is genuinely supported by the evidence.

I would sign for the **stated scale** once C-4 produces measurements at target concurrency.

**What I will not do is treat the absence of evidence as evidence.** The platform failed safely
through a real two-provider outage without inventing a single citation, which is the hardest
property to get right and this team has it. The remaining work is verification, not construction —
and verification is precisely what a signature attests to.
