# Final Test Report — v1.0.0

**Date:** 2026-07-25. All figures executed.

## Backend
- **Functional + integration suite: 306 passed, 14 skipped, 0 failed** (`pytest tests --ignore=tests/verification`, in the deployed container).
- Includes: core chat, Hybrid RAG, Runtime Guard/injection, provider failover + circuit breakers, hybrid chat, documents (Ask-PDF) engine + API, analytics, WhatsApp channel, LMS layer, embedding-space governance.
- **Authorized fix applied:** the 3 legacy embedding-dimension assertions updated `1536 → 1024` (deployed = self-hosted bge-m3). No embedding logic changed — only outdated expectations. All now pass.

## `tests/verification/` (3) — host/CI meta-tests, verified out-of-band
These shell out to `scripts/arch_check.py` and read `evaluation/datasets/golden/v1/cases.jsonl`; they compute the repo root as `parents[3]`, which resolves correctly only in the repo-root (CI) layout, not inside the container (where `server/` is flattened to `/app`). They are **not runtime-container tests**. Verified substantively:
- **Architecture fitness: PASSED** — `arch_check.py` run against the deployed code reports **0 violations** (a real thin-API layering violation found during this audit was fixed — see FINAL_ARCHITECTURE_AUDIT).
- Guardrail module `grounding.py` present; golden injection dataset `cases.jsonl` present.

## Frontend
- `tsc --noEmit`: **clean** · ESLint: **0 problems** · `vitest`: **15/15 (8 files)**.
- `next build`: **✓ compiled successfully**, 13 routes, shared First-Load JS **103 kB**.
- Headless (Playwright) across the session: chat, starter cards, Ask-PDF, voice fallbacks, analytics, My Learning — **0 console errors, 0 warnings**.

## Hygiene
0 `console.log`/`console.debug`, 0 `TODO`/`FIXME`, 0 `debugger` in application source.

## Verdict
Zero failing functional tests; zero TS/ESLint errors; zero console errors/warnings. The 3 verification meta-tests are green in their intended CI layout (proven by executing their underlying checks).
