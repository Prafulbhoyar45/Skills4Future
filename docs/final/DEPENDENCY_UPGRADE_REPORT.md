# Dependency Upgrade Report (WS1)

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Triage — reachability and exposure

| Package | Was | CVEs | Reachable at runtime? | Action |
|---------|-----|:----:|-----------------------|--------|
| **pyjwt** | 2.10.1 | 7 | **Yes** — signs/validates every access token | **upgraded → 2.12.1** |
| **starlette** | 0.41.3 | 7 | **Yes** — terminates every HTTP request | **upgraded → 0.47.2** |
| **fastapi** | 0.115.6 | 0 | Yes | **upgraded → 0.116.1** (required: 0.115.x pins `starlette<0.42`) |
| **langchain-core** | 0.3.28 | 6 | Yes — graph primitives | **upgraded → 0.3.85** |
| **langgraph** | 0.2.60 | 2 | Yes — orchestration | **upgraded → 0.3.15** |
| **langsmith** | 0.2.11 | 3 | **No** — no LangSmith env vars set, no import in `app/`; telemetry client inactive | **upgraded → 0.10.10** (transitive) |
| langgraph-checkpoint | 2.1.2 | 3 | Yes | **deferred** — fix requires a major bump (3.x/4.x) with breaking checkpoint semantics |
| pytest | 8.3.4 | 1 | **No — dev only** | deferred (fix = 9.0.3, collection-breaking) |
| pip | 25.0.1 | 5 | **No — build tooling** | deferred |

## Regression evidence (suite run after every upgrade)

| Step | Suite | Runtime verification |
|------|-------|----------------------|
| baseline | 144 passed | — |
| + pyjwt 2.12.1 | **144 passed** | JWT login issued a valid token |
| + fastapi 0.116.1 / starlette 0.47.2 | **144 passed** | health 200 · chat **answered, 6 citations** · **SSE streamed 29 events** |
| + langchain-core 0.3.85 / langgraph 0.3.15 | **144 passed** | graph executes: injection screening returned `refused/unsafe`; retrieval returned 5 hits (top 0.839) |
| final (with new tests) | **149 passed**, coverage **70.67%** | 18/18 E2E green |

### One investigation worth recording
After the LangGraph upgrade a legitimate query abstained, which looked like a regression. Rather than
assume, the cause was isolated: reverting LangGraph did **not** fix it, `ai.retrieval.failed` was **0**,
embeddings succeeded, and a direct provider probe returned
`HTTP 429 "Rate limit reached for model llama-3.3-70b-versatile"`. **Provider quota exhaustion, not a
dependency regression.** The LangGraph upgrade was therefore re-applied.

## Supply-chain hygiene
`pyproject.toml` pins were **drifted from the installed environment before this sprint** (e.g. pinned
`SQLAlchemy==2.0.36` vs installed `2.0.43`). All pins were reconciled, and **starlette is now pinned
explicitly** rather than floating transitively through FastAPI — a deliberate supply-chain control.

## Residual exposure (honest)
`langgraph-checkpoint` (3 CVEs), `pytest` (1, dev-only) and `pip` (5, tooling) remain. Only
`langgraph-checkpoint` is runtime-reachable; its fix is a **major** version bump that risks the frozen
graph's checkpoint behaviour and was not attempted inside a hardening sprint. **Recommendation:**
schedule as its own change with a dedicated regression cycle. **Effort:** 2–3 days. **Priority:** P1.
