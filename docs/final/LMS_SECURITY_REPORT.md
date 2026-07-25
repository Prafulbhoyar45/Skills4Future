# LMS — Security Report

**Date:** 2026-07-25.

## Access control (verified)
- **Authentication required.** Every `/lms/*` endpoint needs a valid session (`require_permissions("chat.ask")`); unauthenticated → 401/403 (tested).
- **Students only see their own data.** The LMS service derives the user key from `principal.user_id` — **never** from a request parameter or body. A student cannot request another student's records even by guessing an id (tested: Alice cannot read Bob's course by id; unknown users get nothing).
- **Trainers** see the courses the provider returns for their identity; **admins** see their own My-Learning view and the aggregate LMS analytics.
- **No cross-student exposure** is structurally possible because identity ≠ input.

## Grades integrity
Grades are **read-only**: there is no create/update/delete route (verified: POST/PUT/PATCH/DELETE → 404/405). The AI has no write path and cannot modify grades or submission results.

## AI safety over LMS
`/lms/ask` reuses the existing orchestrator, so Runtime Guard, prompt-injection detection, grounding and citation validation apply identically. Verified: an injection sent via `/lms/ask` is **refused** and leaks no system prompt. The AI **never fabricates marks, submission results, or progress** — those come only from the provider (empty by default).

## Secrets / config
LMS provider selection is env-driven (`S4F_LMS_PROVIDER`); a real connector's credentials would be env-only (no hardcoding). Default `null` exposes nothing.

## Boundary
Live LMS auth mapping (institution user → LMS student id) and connector credentials are **not present**; the isolation model is verified locally with the in-memory provider — live enforcement is "verified by code inspection and local integration tests only."
