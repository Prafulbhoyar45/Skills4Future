# CI Certification

**Date:** 2026-07-24 · Phase 5.1 hardening sprint. All figures are execution output. Incomplete workstreams are reported as incomplete.

## Certification: ❌ **NOT CERTIFIED** — pipeline is not green

| Gate | Command | Result |
|------|---------|:------:|
| Tests | `pytest` | ✅ **149 passed**, 9 skipped |
| Coverage | `--cov=app`, `fail_under = 70` | ✅ **70.67%** |
| Lint | `ruff check .` | ❌ **180 violations** (was 374) |
| Types | `mypy app` (strict) | ❌ **117 errors** in 47 of 223 files |
| Format | `ruff format --check .` | ❌ not run to green |
| E2E (new) | `npx playwright test` | ✅ **18/18** |

**2 of 4 CI gates fail.** The pipeline would block on first push, exactly as the audit predicted.

## Why certification is withheld
Certifying a pipeline that fails on lint and types would be inaccurate. The remaining violations are
overwhelmingly cosmetic (118 line-length) or verified false positives (5 `S105`), but "cosmetic" is
not "passing", and the brief forbids suppressing warnings without justification.

## Path to certification
1. Rewrap 118 long lines; add per-line justified `# noqa` for the 5 verified `S105` false positives
   and the 8 intentional bugbear/bandit findings. **1–2 days.**
2. Resolve 117 mypy strict errors (mostly missing generic parameters). **2–4 days.**
3. Run `ruff format --check` to green. **hours.**
4. Add the E2E job to CI, gated on docker-compose. **1 day.**
