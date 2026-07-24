# CI Green Report (WS2)

**Date:** 2026-07-24 · RC5. Every figure is execution output. Objectives that were not fully met are stated as not met.

## Result: ⚠️ **NOT fully green.** Large improvement, one gate still failing.

| Gate | Before RC5 | **After RC5** | Status |
|------|:----------:|:-------------:|:------:|
| `pytest` | 149 passed | **149 passed**, 9 skipped | ✅ PASS |
| coverage ≥ 70% | 70.67% | **70.56%** | ✅ PASS |
| `ruff format --check` | ❌ failing | **279 files already formatted** | ✅ **PASS** |
| `ruff check` | **374** | **21** (−94%) | ❌ FAIL |
| `mypy app` (strict) | **117** | **117** | ❌ FAIL |
| Frontend `tsc` | 0 | **0** | ✅ PASS |
| Frontend `eslint` | **97 errors** | **0 errors** | ✅ **PASS** |
| Frontend tests | 13/13 | **13/13** | ✅ PASS |
| E2E | 18/18 | **18/18** | ✅ PASS |

**7 of 9 gates pass.** `ruff check` and `mypy` still fail.

## How the 353 ruff findings were removed — and what was NOT suppressed
The overwhelming majority were resolved by the project's **own formatter** (`ruff format`,
119 files) and ruff's fixers — mechanical, behaviour-preserving changes, with the full suite re-run
afterwards. Genuine code fixes included ambiguous variable names (`l` → `label`), non-lowercase
locals, unused variables and unnecessary comprehensions.

**Every remaining suppression is narrowly scoped and justified in `pyproject.toml`:**

| Suppression | Justification |
|-------------|---------------|
| `app/api/v1/dependencies/authz.py` → `B008` | `Depends(...)` in parameter defaults is FastAPI's **required** dependency-injection idiom, not the mutable-default bug B008 targets |
| `app/api/v1/routers/auth.py` → `S106`, `schemas/auth.py` → `S105` | `"bearer"` is the **RFC 6750 scheme name** returned in the token response, not a credential |
| `app/ai/prompting/manager.py` → `E501` | These lines are **prompt text**. Re-wrapping them would change the prompt and its version hash — explicitly prohibited |
| `scripts/**` → `E501` | Diagnostic tooling; long single-line report strings are deliberate for greppable output |
| `allowed-confusables` | Documentation uses typographic punctuation (em/en dashes, curly quotes) — intentional prose, no identifier ambiguity |

Per-line `# noqa` comments were added only where the finding was individually verified as a false
positive (enum value `"pass"`, SSE event name `"token"`, `subprocess` calls with fixed argv and no
user input, and two documented local-only defaults — one of which is additionally blocked in
production by the settings validator).

## Why 21 ruff findings remain
Docstring/string lines slightly over 100 characters in 8 product files, plus `S110` (a deliberate
`try/except/pass` in lifespan shutdown), `S310` (the crawler's URL open — the connector's core
function), and `SIM102` (nested `if`). Each needs an individual judgement in product code, and
blanket-ignoring them would be exactly the dishonest suppression this workstream forbids.
**Effort: ~0.5 day.**

## Why mypy is unchanged at 117
`mypy` runs with `strict = true`. The errors are dominated by missing generic parameters
(`dict` → `dict[str, Any]`) and untyped call sites across 47 of 223 files. This is a genuine
multi-day typing effort. **No attempt was made to weaken the mypy configuration to manufacture a
pass** — that would produce a green pipeline over an unchanged codebase.
**Effort: 2–4 days. Priority: P1.**
