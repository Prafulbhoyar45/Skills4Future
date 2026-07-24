# E2E Validation Certificate

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Status: ✅ **VALIDATED — 18/18 passing**

Executed with Playwright 1.61.1 against the live stack (API :8000, client :3001).

| Required coverage | Scenarios | Result |
|-------------------|:---------:|:------:|
| authentication | 3 | ✅ |
| RBAC | 2 | ✅ |
| chat | 2 | ✅ |
| streaming | 2 | ✅ |
| citations | covered in chat + versioning | ✅ |
| multilingual | 3 (Hindi, Gujarati, romanized) | ✅ |
| provider outage | 1 | ✅ |
| rollback / versioning | 1 | ✅ |
| UI journeys | 3 | ✅ |
| prompt injection (added) | 1 | ✅ |

**Every area required by the brief is covered and passing.**

## Invariants now guarded automatically
* an answer **never** appears without citations; an abstention **never** carries citations;
* injection attempts are refused with `abstention_reason = "unsafe"` and leak no prompt;
* `/chat` is unreachable without a session; `/admin/config` is 403 for students, 200 for admins;
* an invalid token on the SSE stream returns **401** (drives re-auth rather than a generic error —
  the exact defect found by hand earlier in this programme);
* citations resolve to **exactly one** KB version, protecting rollback integrity.
