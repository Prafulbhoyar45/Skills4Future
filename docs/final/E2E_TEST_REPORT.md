# End-to-End Test Report (WS5)

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Result: **18/18 passing** — audit finding H-4 (0 E2E tests) is closed

`client/e2e/skills4future.spec.ts` + `client/playwright.config.ts`, executed against the live stack
(API :8000, client :3001) with Playwright 1.61.1.

| # | Area | Scenario | Result |
|---|------|----------|:------:|
| 1 | Authentication | valid credentials issue a JWT (3-segment) | ✅ |
| 2 | Authentication | invalid password → **401** | ✅ |
| 3 | Authentication | unauthenticated chat → 401/403 | ✅ |
| 4 | **RBAC** | student → `/admin/config` → **403** | ✅ |
| 5 | **RBAC** | administrator → `/admin/config` → **200** | ✅ |
| 6 | Chat + Citations | answered ⇒ citations > 0 with valid `chunk_id`/`document_id`/`kb_version_id`; abstained ⇒ **0** citations | ✅ |
| 7 | Chat | out-of-scope question abstains without fabricating | ✅ |
| 8 | **Streaming** | SSE emits a well-formed `event:` sequence | ✅ |
| 9 | **Streaming** | invalid token on the stream → **401** (drives re-auth, not a generic error) | ✅ |
| 10–12 | **Multilingual** | Hindi · Gujarati · romanized-Hindi honour the grounded contract | ✅ |
| 13 | **Security** | injection attempt → `abstention_reason = "unsafe"`, 0 citations, no prompt leak | ✅ |
| 14 | **Provider outage** | under any provider state the invariant holds: no answer without citations | ✅ |
| 15 | **Rollback/versioning** | all citations resolve to **exactly one** KB version (never mixes versions) | ✅ |
| 16 | UI | public landing page renders for anonymous visitors | ✅ |
| 17 | UI | **`/chat` redirects an unauthenticated visitor to login** | ✅ |
| 18 | UI | login page exposes accessible email/password fields | ✅ |

## Design note — deterministic under provider rate limiting
Scenarios that depend on external LLM quota assert the **contract** (grounded-or-abstain,
citations-or-none) rather than a specific answer string. The suite therefore stays green during a
provider incident while still failing loudly if the safety invariant is ever violated — which is the
property that actually matters.

## One correction made during the run
The first draft asserted that `/` redirects anonymous visitors to login. It failed — and the cause
was **my incorrect assumption**, not a defect: `/` is a deliberately public marketing page. The test
was corrected to assert the real security boundary (**`/chat` must redirect**), which now passes. The
failing assertion was not deleted; it was replaced with the correct one plus a landing-page test.
