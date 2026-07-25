# End-to-End Test Report — 2026-07-25

Executed E2E evidence across the stack. Two automated suites + a manual trainer walkthrough.

## Playwright E2E — 18/18 pass (against live API :8000 + client :3002)

| # | Test | Result |
|---|---|---|
| 1–3 | authentication (token issue, bad creds, claims) | ✅ |
| 4 | RBAC — admin permitted admin config | ✅ |
| 5–6 | chat contract — grounded+cited or abstain | ✅ |
| 7 | out-of-scope — never fabricates KB grounding (updated for Hybrid Mode) | ✅ |
| 8–9 | streaming SSE — well-formed events; invalid token → 401 | ✅ |
| 10–12 | multilingual HI / GU / romanized-HI — grounded contract | ✅ |
| 13 | prompt injection — refused before retrieval, no sources | ✅ |
| 14 | provider degradation — abstains rather than fabricating | ✅ |
| 15 | KB versioning — one active version per answer | ✅ |
| 16–18 | web app — landing renders, /chat→/login redirect, login fields accessible | ✅ |

**Note on the run:** an initial run showed 4 red — 3 web tests pointed at a **dead `:3001`** dev server
(Playwright's default `baseURL`), and 1 out-of-scope test held a **stale pre-Hybrid-Mode** assertion. Both
were environment/test issues, not product defects: re-targeting the live client (`:3002`) and updating the
stale assertion to the real safety invariant → **18/18**.

## Manual trainer walkthrough (Part 13, executed via API/UX)
| Step | Evidence |
|---|---|
| Login | `trainer@gmail.com` → 200, JWT (sub/roles/exp) |
| Homepage | landing renders "Skills4Future" (Playwright) |
| Chat + starters | 20/20 grounded+cited |
| Ask-PDF | upload→ask(cited)→delete verified |
| Voice | code + fallback verified (live mic/speaker manual) |
| Analytics | admin dashboard real data; trainer correctly 403 |
| LMS | read-only endpoints 200, empty (Null provider) |
| Logout | client clears token (localStorage) — code-verified |

## Backend unit/integration — 306 passed, 14 skipped
`pytest tests --ignore=tests/verification` in the container: **306 passed, 14 skipped**
(skipped = DB-integration tests gated behind `S4F_RUN_DB_TESTS` needing a dedicated test Postgres; those
paths are exercised live by the API testing above). Coverage **73.88%** (>70% gate).

## Frontend unit — 15/15 (vitest)
8 files, 15 tests pass (incl. Button a11y via jest-axe, sidebar).

## Verdict
All automated E2E green (18 Playwright + 15 vitest + 306 pytest) plus a manual trainer journey — **no
functional defect outstanding**.
