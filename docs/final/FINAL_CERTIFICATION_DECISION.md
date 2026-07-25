# Final Certification Decision

**Date:** 2026-07-24 · **Board:** independent Enterprise Architecture Review Board, acting as the
Production Certification Committee. **Method:** every claim re-verified by execution; nothing
accepted on assertion.

---

# ⚠️ **READY WITH CONDITIONS**

Two of four blockers are closed by execution evidence. Two cannot be closed from this environment,
and neither is an engineering deficiency.

---

## Blocker status

| Blocker | Status | Decisive evidence |
|---------|:------:|-------------------|
| **C-1** Structural active-version enforcement | ✅ **CLOSED** | `ERROR: duplicate key value violates unique constraint "uq_kb_versions_single_active_per_tenant"` — DETAIL confirms `NULLS NOT DISTINCT` is operative. Previously the same statement returned `UPDATE 2` |
| **C-2** Runtime guard rejection paths | ✅ **CLOSED** | Coverage 44% → **98%**; 11 tests covering wrong provider/model/dimension/metric/normalization/missing-metadata plus acceptance and cache behaviour |
| **C-3** Live end-to-end serving | ❌ **NOT VERIFIED** | `GEMINI LIVE EMBED: FAIL ResourceExhausted` ×3; `openai key present: False`. Live query → `abstained / NO_CONTEXT / 0 citations` |
| **C-4** Concurrency validation | ⚠️ **PARTIAL** | Retrieval tier measured 1→100 concurrent, **0% errors**, ~240 req/s plateau. End-to-end concurrency NOT VERIFIED |

## Why not ENTERPRISE CERTIFIED

Certification requires that no verification remains outstanding. Two do:

1. **The platform cannot answer a question today.** A live query returns `abstained / NO_CONTEXT`.
   Behaviour is *safe* — no fabricated answer, no invented citation — but safe failure is not
   service, and no signature should describe a non-serving system as certified.
2. **End-to-end behaviour under concurrency has never been observed.** The infrastructure tier is
   now measured and healthy, but the tier that consumes provider quota is unmeasured.

Both trace to a single external cause: **no usable embedding credential**. No work in this
repository can close either.

## Why not REJECTED

The architectural blockers are gone, and that is supported by execution rather than judgement:

* The invariant at the centre of ADR-015 is now **enforced by PostgreSQL**, not by a runbook. The
  audit's reproduction (`UPDATE 2`) no longer succeeds.
* The enforcement component that had **never executed its rejection path** now has every rejection
  cause under test, plus the three cases where it must deliberately *not* reject.
* Resolver non-determinism — the mechanism by which validation and retrieval could disagree — is
  removed in both resolvers.
* Quality gates hold: **237 tests** (was 226), ruff clean at CI scope, mypy 113 against a 115
  baseline, schema reproducible from migrations (10 migration tests pass).
* The freeze was respected: no change to LangGraph, RAG, prompts, chunking, retrieval semantics,
  APIs or the frontend. The only application change is an `ORDER BY` that C-1 explicitly required.

## Remaining conditions — with explicit justification

### Condition 1 — Restore embedding capability, then execute C-3 live · **P0**

*Justification:* the platform serves no user question. Every "answered" demonstration on file
substituted a stored vector, which is explicitly not acceptable evidence. Until five live questions
run end-to-end, functional capability is unproven.
*Owner:* procurement — Gemini paid tier, or an OpenAI credential plus the KB v4 migration (adapter,
allow-list, settings, probe and migration spec all already exist).
*Closes:* C-3.

### Condition 2 — Re-run C-4 end-to-end once embeddings are live · **P0 for the stated scale**

*Justification:* the measured 240 req/s ceiling covers only the provider-independent tier. Embedding
and generation concurrency remain unmeasured. Note the measured arithmetic: infrastructure exceeds
the Gemini free-tier ceiling by ~20,779×, so the binding constraint is the provider tier — capacity
planning should be done against the *paid* quota actually purchased.
*Closes:* the C-4 remainder.

### Condition 3 — Make DB-gated tests executable in CI · **P1**

*Justification:* CI runs bare `pytest` with no PostgreSQL, so migrations — including the C-1
invariant that now carries the platform's most important guarantee — are never verified
automatically. Additionally, **8 pre-existing async DB tests error on Windows** with
`Psycopg cannot use the 'ProactorEventLoop'`; they need an event-loop policy in the test harness.
This is a harness defect, not a production one (production sets the correct policy), and it is
expected to be absent on Linux CI — but that expectation is **NOT VERIFIED** here.
*Closes:* an audit gap, not a certification blocker.

## Certification scope

| Deployment shape | Verdict |
|------------------|---------|
| Single-tenant pilot, embeddings restored, limited concurrency | **Certifiable on Condition 1 alone** |
| Thousands of concurrent enterprise users | **Requires Conditions 1 + 2** |
| Multi-tenant | **Not certified** — active-version *uniqueness* is now tenant-correct, but the resolvers still do not filter by `tenant_id` (latent; `tenants=0` today) |

## Signature position

Asked previously whether I would sign for thousands of concurrent enterprise users, I answered **NO**
and gave three reasons. Two are now resolved:

| Prior objection | Now |
|-----------------|-----|
| Cross-space serving reachable via two active versions | **Resolved** — database rejects it |
| The guard preventing it had never executed its rejection path | **Resolved** — 98% coverage, all paths |
| The system answers no questions; no concurrency evidence | **Partially resolved** — infrastructure concurrency measured at 0% errors; **still answers nothing** |

**My position remains NO for the stated scale**, on one ground only: a platform that cannot answer a
question, and whose provider-dependent path has never been exercised concurrently, is not something I
will attest to.

**I would sign for a single-tenant pilot the moment Condition 1 is met** — that scope is genuinely
supported by the evidence now on record.

What changed in this cycle is the *kind* of remaining risk. Before, the outstanding items were
engineering defects with unknown behaviour. Now they are two procurement-gated verifications with a
known cause, a known remedy, and a platform that fails safely while it waits.
