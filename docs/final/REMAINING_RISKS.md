# Remaining Risks

**Date:** 2026-07-24 · Independent ARB. Ordered by exposure, not by ease of fixing.

## R-1 · Cross-space serving via two simultaneously active KB versions

**Likelihood: Low · Impact: Critical · Confidence: HIGH (EXEC)**

`ix_kb_versions_active` is a plain partial index, not unique. Two versions were set active in a live
transaction and the database accepted it (`ACTIVE COUNT AFTER SETTING TWO: 2`). Two independent
resolvers then pick arbitrarily — `.first()` and `LIMIT 1`, neither with `ORDER BY` — so the space
guard can validate version A while retrieval reads version B.

If those versions occupy different spaces, the guard **passes** and the system serves
confidently-cited wrong answers. This is the exact failure ADR-015 was created to make impossible,
and it survives because the invariant lives in a runbook rather than in the schema.

*Residual after fix:* negligible. A unique partial index plus deterministic ordering closes it.

## R-2 · The enforcement path that prevents R-1 has never executed

**Likelihood: Certain (already true) · Impact: High · Confidence: HIGH (EXEC)**

`space_guard.py` sits at 44% coverage with `check()` uncovered, and no test references the guard.
R-1 makes the mismatch state reachable; R-2 means nothing would catch a regression in the code meant
to detect it. The two compound.

## R-3 · Unknown behaviour at the stated concurrency

**Likelihood: Unknown · Impact: High · Confidence: HIGH that evidence is absent (NOT VERIFIED)**

No load harness exists. Specific unknowns: a 30-connection pool against thousands of users; provider
rate limits under parallel embedding calls; the readiness probe's 1.75 s cold path under
simultaneous probes; LangGraph memory under concurrent graph instances.

This is not a prediction of failure — it is an absence of evidence at the scale being certified.

## R-4 · Service is non-functional pending quota restoration

**Likelihood: Certain (current state) · Impact: High · Confidence: HIGH (EXEC)**

A live query returns `abstained / NO_CONTEXT`. The failure is *safe* — no fabrication — and
self-healing when the quota window resets, but a platform that answers nothing cannot be certified
functional. Mitigations already specified: paid tier, or the KB v4 migration.

## R-5 · Defective migrations can reach production

**Likelihood: Medium · Impact: High · Confidence: HIGH (INSP)**

CI runs bare `pytest` with no Postgres. Schema reproducibility and DB integration are `skipif`-gated
and silently skipped. They pass when run by hand — so the risk is entirely one of automation, and
the fix is a CI service container.

## R-6 · Frontend regressions are undetectable

**Likelihood: Medium · Impact: Medium · Confidence: HIGH (INSP)**

18 Playwright scenarios exist; nothing runs them. Auth, RBAC and chat contracts could break without
any signal.

## R-7 · Multi-tenant deployment would select the wrong KB

**Likelihood: Low today · Impact: Critical if tenants are introduced · Confidence: HIGH (EXEC)**

Neither resolver filters `tenant_id`, though the schema is tenant-aware. Currently latent:
`tenants=0`, all KB versions have `tenant_id IS NULL`. This is a **deployment constraint**, and
should be documented as one rather than left implicit.

## R-8 · OpenAI adapter unproven on the wire

**Likelihood: Medium at migration · Impact: Medium · Confidence: HIGH (NOT VERIFIED)**

Construction, configuration selection, width assertion and error classification are verified; no
request has ever been made. Contained by Gate 0 of the migration plan — the risk is schedule, not
safety.

## R-9 · Readiness flapping under provider latency

**Likelihood: Low · Impact: Medium · Confidence: HIGH (EXEC)**

Cold readiness is 1.75 s of external network I/O (warm 7 ms, 60 s TTL). A slow provider could push
probes past orchestrator timeouts and cycle pods for reasons unrelated to service health.

## R-10 · Vector search behaviour at scale

**Likelihood: Medium as the corpus grows · Impact: Medium · Confidence: HIGH (NOT VERIFIED)**

HNSW (`m=16, ef_construction=64`) has only ever held 335 vectors. No `ef_search` tuning evidence.
Backlog M-05.

## R-11 · No circuit breaker

**Likelihood: Certain during an outage · Impact: Low-Medium · Confidence: HIGH (INSP)**

~3.8 s of retries per request while a provider is down, with `[grok, ollama]` where ollama is not
installed — so there is effectively no fallback. Honestly documented; backlog M-06.

## Risks explicitly assessed and found acceptable

| Risk considered | Why acceptable |
|-----------------|----------------|
| Silent mock embeddings | Factory raises; 10 tests; boot-fatal in production |
| Secret leakage | Key only in git-ignored `.env`; unhandled errors leak nothing |
| KB mutation during migration | Additive/nullable DDL; md5 identical before and after |
| Benchmark draining serving quota | Enforced where the embedder is constructed, not only in scripts |
| Fabricated answers under provider failure | Grounded-or-abstain held through a two-provider outage |
| Architecture drift during this work | `git status`: 0 files changed under `client/` or `server/app/api/` |
