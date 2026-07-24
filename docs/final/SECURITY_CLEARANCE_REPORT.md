# Security Clearance Report

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Clearance: **CONDITIONAL** — critical backend exposure cleared, frontend exposure remains

| Finding | Before | **After** |
|---------|--------|-----------|
| pyjwt (auth) — 7 CVEs | ❌ | ✅ **2.12.1** |
| starlette (HTTP) — 7 CVEs | ❌ | ✅ **0.47.2** (+ fastapi 0.116.1) |
| langchain-core — 6 CVEs | ❌ | ✅ **0.3.85** |
| langgraph — 2 CVEs | ❌ | ✅ **0.3.15** |
| langsmith — 3 CVEs | ❌ | ✅ **0.10.10** (not runtime-reachable regardless) |
| langgraph-checkpoint — 3 CVEs | ❌ | ❌ **deferred** (major bump; runtime-reachable) |
| **Frontend — 1 critical + 2 high** | ❌ | ❌ **NOT REMEDIATED** |
| pytest / pip | ❌ | ❌ deferred (**dev/tooling only, not runtime-reachable**) |

## Controls re-verified after all upgrades
JWT login issues valid tokens · RBAC enforced (student 403 / admin 200, E2E-verified) ·
**prompt-injection refused pre-retrieval** with `abstention_reason="unsafe"` and 0 citations ·
grounded-or-abstain intact · citations bound to exactly one KB version · SSE 401 handling correct ·
0 secrets in 944 tracked files.

## Blocking condition
**The frontend critical vulnerability was not remediated.** Its fix requires `next@15.5.21`, outside
the current dependency range, and a framework upgrade with visual/interaction regression is not
appropriate inside a hardening sprint that must preserve frontend contracts. **Effort:** 2–4 days.
**Priority:** P0 — this alone prevents full security clearance.
