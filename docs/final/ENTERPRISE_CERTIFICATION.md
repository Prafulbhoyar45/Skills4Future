# Enterprise Certification

**Date:** 2026-07-24 · **Board:** Enterprise Production Acceptance Board — final independent
authority before production deployment.

---

# ⚠️ **READY WITH CONDITIONS**

Certification is **not** upgraded to ENTERPRISE CERTIFIED.

---

## The governing rule

> *"Certification may only be upgraded if every Production Acceptance Test succeeds using real
> providers without substitutions."*

**PAT-2, PAT-3 and PAT-5 did not succeed using real providers.** The rule admits no discretion, and
this board applies it as written.

## Acceptance results

| PAT | Status | Decisive evidence |
|-----|:------:|-------------------|
| PAT-1 Credentials & startup | ⚠️ PARTIAL | Platform-side checks pass; `openai key: ABSENT`, Gemini `ResourceExhausted` ×4 |
| PAT-2 End-to-end execution | ❌ NOT VERIFIED | 21/21 question×language cells unexecutable |
| PAT-3 Provider-backed concurrency | ❌ NOT VERIFIED | Cannot sweep a provider that rejects every request |
| PAT-4 Negative validation | ✅ PASSED | 11/11 cases, **0 unsafe** |
| PAT-5 Rollback | ⚠️ PARTIAL | Mechanism verified; KB v4 does not exist |
| PAT-6 Benchmark isolation | ✅ PASSED | Refused on production (exit 1); different keys bound (`b0962662e937` ≠ `4d3e66cdac1f`) |
| PAT-7 Observability | ✅ PASSED | Full signal set; **0 secrets** across 2,394 chars |

## Why not REJECTED

Nothing found in this cycle is an engineering defect. The platform behaved correctly in every test
that could be executed:

* **Every negative case failed safely** — 11/11, zero unsafe outcomes, no fabricated answers, no
  contract violations.
* **The single-active-KB invariant is enforced by PostgreSQL**, not procedure — a second activation
  raises `IntegrityError`.
* **Cross-space serving is refused at three layers** — startup, runtime guard, readiness.
* **Benchmark isolation works**, and the fingerprints prove it is real rather than nominal.
* **No secrets are logged**, verified by scanning every emitted field.
* **Quality gates hold** — 237 tests, ruff clean, mypy 113 vs a 115 baseline, 0 frozen-surface changes.

Under a total dependency failure the platform abstained with zero citations and zero confidence, and
its diagnostics named the true cause. That is the hardest property in a RAG system to get right.

## Why not ENTERPRISE CERTIFIED

**The platform has never answered a single question with a live embedding provider.**

Four independent probes across this cycle returned `ResourceExhausted`. No alternative credential
exists. Consequently the acceptance tests that prove *service* — as opposed to *safe failure* — could
not run. Certifying now would attest to something no evidence supports.

## Remaining conditions

### Condition 1 — Provide a usable embedding credential · **P0**
Gemini paid tier, **or** an OpenAI key plus the KB v4 migration. The adapter, allow-list entry,
settings, capability probe and migration spec already exist; no code change is required.
*Unblocks:* PAT-1, PAT-2, PAT-3, PAT-5.

### Condition 2 — Execute PAT-2 (21 cells), PAT-3 (5 levels) and PAT-5 (v4 → v3) · **P0**
No substitutions. Then this board re-convenes.

### Condition 3 — Correct two failure-kind misclassifications · **P3**
Wrong API key reports `not_configured` instead of `unauthorized`; provider-unavailable reports
`other` instead of `unavailable`. Not unsafe — every case still refused — but both misdirect an
operator following the runbook.

*Note:* Conditions 1 and 2 are **procurement and verification**, not construction. The board found no
outstanding implementation work.

## Scope statement

| Deployment shape | Verdict |
|------------------|---------|
| Single-tenant pilot, limited concurrency | **Certifiable on Condition 1 + PAT-2** |
| Thousands of concurrent enterprise users | **Requires Conditions 1 + 2 in full** |
| Multi-tenant | **Not certified** — active-version *uniqueness* is now tenant-correct (`NULLS NOT DISTINCT` on `tenant_id`), but the resolvers do not filter by tenant (latent; `tenants=0`) |

---

# FINAL QUESTION

> Assume tomorrow this platform will serve thousands of enterprise users. Would you, personally,
> approve production deployment?

## **NO**

Supported exclusively by execution evidence:

1. **The platform cannot answer a question.** Live query, unmodified production path:
   `outcome=abstained | reason=no_context | citations=0`. Embedding provider: `ResourceExhausted`,
   four probes.
2. **The provider-backed path has never executed under concurrency.** PAT-3 produced no
   provider-backed measurement at any level. The only concurrency data on record
   (240 req/s, 0% errors) comes from the provider-*independent* tier using a pre-computed vector —
   the substitution PAT-3 prohibits.
3. **No live end-to-end result exists in any language.** 21 of 21 required cells NOT VERIFIED.

I will not approve a deployment for thousands of users on the strength of tests that could not be
run. The measured evidence describes a platform that fails safely, not one that serves.

**What I would approve today:** nothing at the stated scale. **What I would approve the moment
Condition 1 is met and PAT-2 passes:** a single-tenant pilot — that scope is genuinely supported by
the record.

The distinction matters for anyone reading this after an incident: the remaining risk is not unknown
behaviour in the software. It is **unmeasured behaviour of the software against a provider it has
never been allowed to call.**
