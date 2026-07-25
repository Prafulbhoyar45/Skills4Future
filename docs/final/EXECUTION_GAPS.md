# Execution Gaps — What Is Claimed vs What Is Proven

**Date:** 2026-07-24 · Independent ARB. This document exists to separate *verified* from *asserted*.

## Verification ledger

| Capability | Executed | Tests | Inspected | Live production | Verdict |
|------------|:--------:|:-----:|:---------:|:---------------:|---------|
| Embedding-space abstraction (`space_id`) | ✅ | ✅ 23 | ✅ | n/a | **Proven** |
| KB version records its space | ✅ backfill | — | ✅ | n/a | **Proven** |
| Startup space validation | ✅ refusal shown | ✅ 13 | ✅ | ✅ boots | **Proven** |
| **Per-query space guard (rejection)** | happy path only | ❌ **none** | ✅ | ❌ | **NOT PROVEN** |
| Readiness space-mismatch path | ❌ | ❌ **none** | ✅ | ❌ | **NOT PROVEN** |
| Mock-provider prevention | ✅ | ✅ 10 | ✅ | n/a | **Proven** |
| Benchmark credential isolation | ✅ both ways | ✅ | ✅ | ❌ never run in anger | **Proven (mechanism)** |
| KB v3 immutability | ✅ md5 identical | — | ✅ | n/a | **Proven** |
| Migration reversibility | ✅ down+up, data intact | ✅ (gated) | ✅ | ❌ | **Proven locally, not in CI** |
| Rollback | ✅ v3→v1→v3 | — | ✅ | ❌ committed rollback never run | **Partially proven** |
| Retrieval / citations / LangGraph | ✅ answered, 6 citations | ✅ | ✅ | ❌ **substituted embedder** | **Proven only with substitution** |
| **End-to-end with the real embedder** | ✅ → abstains | — | — | ❌ | **FAILS today** |
| OpenAI adapter | ✅ construction/config | ✅ 6 | ✅ | ❌ **no live call** | **NOT PROVEN on the wire** |
| Provider quota telemetry | ✅ real Groq headers | ✅ | ✅ | ❌ | **Proven (Groq only)** |
| **Concurrency / load** | ❌ | ❌ | ❌ | ❌ | **NOT VERIFIED** |
| **Vector search at scale** | 335 vectors only | — | ✅ | ❌ | **NOT VERIFIED** |
| Frontend E2E | ❌ not run | exists, unrun | ✅ | ❌ | **NOT VERIFIED** |
| Multi-tenant correctness | ✅ 0 tenants | ❌ | ✅ | ❌ | **NOT APPLICABLE / latent gap** |

## The five gaps that matter

### G-1 · The safety guard's rejection path has never executed
```
space_guard.py  55 stmts  28 miss  44%   missing 87-114  ← check(): cache, mismatch, raise
grep -r "EmbeddingSpaceGuard\|space_guard" tests/  → no matches
```
Enforcement is claimed complete on one manual happy-path call. **The rejection path — its entire
purpose — is unexecuted production code.**

### G-2 · No evidence of more than one concurrent request
No load harness exists anywhere in the repo. All performance data is single-request. Deployment
target is thousands of concurrent users; database pool caps at 30 connections.

### G-3 · The system answers nothing today
```
outcome=abstained  reason=NO_CONTEXT  cites=0     ← real embedder, no substitution
```
Every "answered" demonstration on record substituted a stored vector for the embedding call. That
substitution is legitimate for isolating pipeline health, but it is **not** evidence of end-to-end
service.

### G-4 · Migrations and E2E never run in CI
`ci.yml` runs bare `pytest` — no Postgres service, no `S4F_RUN_DB_TESTS`, no Playwright. The
"226 passing" figure excludes all schema and browser verification. Both pass when run manually
(5 migration tests green during this audit), which makes the gap purely one of automation.

### G-5 · Rollback proven only inside an uncommitted transaction
The rollback test flipped v3→v1→v3 within a single transaction, so **no intermediate state was ever
committed** and no process ever served traffic against the rolled-back version. The SQL is proven;
the operational procedure — restart, readiness recovery, serving from the previous version — is not.

## Where claims overstate evidence

| Claim in prior reports | Reality |
|------------------------|---------|
| "Embedding Space Governance complete" | Startup half proven; runtime half untested (G-1) |
| "Rollback validated" | SQL validated; committed operational rollback not performed (G-5) |
| "226 tests passing" | True, but excludes migrations and E2E in CI (G-4) |
| "Validation matrix passed" | True; the matrix used a substituted embedder for the answer path (G-3) |
| "Enterprise production ready" | Not supported at the stated concurrency — no load evidence (G-2) |

None of these are false statements. Each is a **narrower** result than the wording implies, and the
distinction matters at certification.

## Explicitly NOT VERIFIED

* Behaviour above one concurrent request.
* Any OpenAI API call.
* HNSW recall/latency beyond 335 vectors.
* Frontend behaviour against the current backend.
* Cross-tenant isolation (no tenants exist).
* Service recovery after a committed rollback.
