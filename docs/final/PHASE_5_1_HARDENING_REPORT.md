# Phase 5.1 Hardening Report

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Workstream outcomes

| WS | Objective | Outcome |
|----|-----------|---------|
| 1 | Supply chain | ✅ **6 packages upgraded** (pyjwt, starlette, fastapi, langchain-core, langgraph, langsmith) — **19 of 26 runtime-reachable CVEs cleared**; 3 deferred with justification |
| 2 | Vector search | ✅ **Resolved as correct behaviour** — index proven functional; planner proven right (cost 17 vs 798; forcing it is 100× slower). No change made. |
| 3 | Resilience | ✅ **Option B** — documentation aligned to implementation; **5 tests** now pin both sides so prose cannot drift from code again |
| 4 | CI quality | ⚠️ **Partial** — ruff **374 → 180** (−52%); mypy **117 unchanged**; tests + coverage pass. **Not green.** |
| 5 | E2E testing | ✅ **18/18 passing** across auth, RBAC, chat, streaming, citations, multilingual, injection, provider outage, rollback, UI |

## Verification totals
Backend **149 passed / 0 failed**, coverage **70.67%** · E2E **18/18** · frontend unit **13/13** ·
runtime: health 200, JWT login, chat answered with 6 citations, SSE 29 events, injection refused.

## Judgement calls made (stated for review)
1. **`langgraph-checkpoint` not upgraded.** Its fix is a major version bump touching checkpoint
   semantics of the frozen graph — inappropriate risk inside a hardening sprint.
2. **Circuit breaker not implemented.** Both options were sanctioned; implementing one is feature
   work with routing risk, so documentation was aligned instead and the gap recorded openly.
3. **No lint suppression to reach green.** Raising `line-length` or blanket-ignoring `S105` would
   have manufactured a pass; the remaining 180 findings are reported instead.
4. **HNSW left alone.** Evidence showed forcing the index degrades latency 100×.

## What this sprint did NOT fix
Observability (no exporter/dashboards/alerts), indirect prompt injection, DR plan, frontend
accessibility depth, mypy strict compliance, ruff green, and large-scale vector benchmarking.
