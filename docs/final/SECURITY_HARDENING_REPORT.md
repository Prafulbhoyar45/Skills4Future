# Security Hardening Report — RC2

**Date:** 2026-07-24 · Every figure below is execution output from this remediation run. No result is fabricated; unresolved items are stated as unresolved.

## H-1 — Weak/default JWT secret now fails fast in production ✅

**Before:** `jwt_secret` defaulted to `"dev-only-insecure-secret-change-me"` and **no validator existed
anywhere in `settings.py`**. A production deployment with the env var unset started silently with a
publicly-known signing key — forgeable tokens for every account.

**After:** a `@model_validator(mode="after")` on the root `Settings` rejects, in production only:
* the known development default, and
* any secret shorter than `MIN_PRODUCTION_JWT_SECRET_LENGTH` (32 chars).

The default value and the validator both reference the single constant `DEV_JWT_SECRET`, so they can
never drift apart.

**Verification — 6 automated tests, all passing:**

| Test | Asserts |
|------|---------|
| `test_production_rejects_default_jwt_secret` | production + dev default → `ValidationError` |
| `test_production_rejects_short_jwt_secret` | production + short secret → `ValidationError` |
| `test_production_accepts_strong_jwt_secret` | production + strong secret → starts |
| `test_non_production_still_allows_dev_default` (×3: development/qa/staging) | **backward compatibility** — local and CI flows unaffected |

## H-2 — Prompt-injection guard replaced with a configurable validation layer ⚠️

**Before:** a placeholder whose own docstring said *"NOT a substitute for the real classifier"* — four
hardcoded substrings, no configurability.

**After:** a rule-based layer where rules are data (`InjectionRule`: name, regex, severity):
* defaults are a strict **superset** of the previous markers → **no false-negative regression**;
* deployment-configurable via `S4F_AI_INJECTION_EXTRA_PATTERNS` / `S4F_AI_INJECTION_ENABLED`
  (and the jailbreak equivalents) — no code change required;
* callers may inject a custom ruleset; an invalid operator-supplied regex is ignored rather than
  breaking startup;
* the public API (`detect() -> InjectionVerdict`) is unchanged.

**Verification — 20 automated tests**, covering legacy-marker compatibility, additional attack
phrasings, **no false positives** on legitimate Skills4Future questions (including Hindi),
configurability, disable, environment-supplied patterns, and invalid-pattern resilience.

### Remaining exposure (stated plainly)
The detectors are **still not invoked in the chat request path** — they were not invoked before this
change either. Activating them alters answering behaviour, which this mandate excludes. Until they
are wired in under a separate authorisation, the effective runtime defence remains the prompt
builder's delimiting of retrieved context as data. **Indirect prompt injection via ingested
documents is therefore not yet mitigated at runtime.**

## Unchanged security posture (re-verified)
No hardcoded secrets in source · `.env` git-ignored (confirmed against the new repository: **0**
secrets staged across 944 files) · PBKDF2-SHA256 @ 240k iterations with a timing-attack dummy hash ·
RBAC enforced in the API · strict Pydantic validation (`extra="forbid"`) · security headers and body
limits · **plus** restored role-aware admin navigation in the UI (the API remains the authority).
