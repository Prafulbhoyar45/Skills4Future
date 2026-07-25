# Credential Isolation Guide

**Date:** 2026-07-24 · Why benchmark jobs can no longer take production down.

## The problem this solves

Both quota exhaustions on 2026-07-24 were caused by **evaluation work spending the serving
budget**, not by user traffic. A 295-question benchmark consumed the 1000/day embedding allowance;
diagnostic generation consumed the per-model token budget. Provider quotas are enforced **per
project/key**, so credential separation is the only mechanism that actually prevents one workload
from starving another. Scheduling, rate limiting and good intentions do not — they share the meter.

## Profiles

| Profile | Purpose | Key variables |
|---------|---------|---------------|
| `production` | Serving user traffic | `GOOGLE_API_KEY`, `GROK_API_KEY` |
| `evaluation` | Quality evaluation, QA suites | `S4F_AI_EVALUATION_GEMINI_API_KEY`, `S4F_AI_EVALUATION_GROK_API_KEY` |
| `benchmark` | Bulk benchmarks, load tests | `S4F_AI_BENCHMARK_GEMINI_API_KEY`, `S4F_AI_BENCHMARK_GROK_API_KEY` |
| `development` | Local development | `S4F_AI_DEVELOPMENT_*`, else the plain names |

Selected with `S4F_AI_CREDENTIAL_PROFILE`. **Default: `development`** — a job must opt *in* to
production credentials rather than inherit them by omission, because omission is exactly how the
outage happened.

## Enforcement

1. **Non-production profiles cannot fall back to production keys.** `evaluation` and `benchmark`
   *must* supply their own; omission raises at settings construction:
   ```
   ValueError: credential profile 'benchmark' requires its own credentials: set
   S4F_AI_BENCHMARK_GEMINI_API_KEY, S4F_AI_BENCHMARK_GROK_API_KEY. Falling back to production
   keys is refused — bulk jobs must not spend the serving quota.
   ```
   Verified: with `GOOGLE_API_KEY=PRODKEY` set and no benchmark keys, `Settings()` refuses and the
   production key never reaches `ai.gemini_api_key`.

2. **Production environment requires the production profile.** `S4F_ENVIRONMENT=production` with any
   other profile is boot-fatal — serving traffic on evaluation credentials would hit evaluation
   limits.

3. **The benchmark script refuses to run on the wrong profile.** `scripts/kb_benchmark_500.py`
   exits before its first call:
   ```
   REFUSING TO RUN on credential profile 'development'.
   This benchmark issues one embedding request per question and has previously
   exhausted the production quota, taking the assistant offline.
   ```
   A comment would not have prevented the outage; a guard does.

## Verifying separation without handling secrets

`credential_fingerprint()` returns a stable 12-character SHA-256 prefix — enough to confirm two
environments use *different* keys, useless for authentication:

```python
from app.config import credential_fingerprint, get_settings
print(credential_fingerprint(get_settings().ai.gemini_api_key))   # e.g. "3f9c1a02be77"
```

Tested: not reversible, no `gsk_`/`AIza` prefix, stable, distinct inputs differ, `None` → `None`.

## Running a benchmark safely

```bash
export S4F_AI_CREDENTIAL_PROFILE=benchmark
export S4F_AI_BENCHMARK_GEMINI_API_KEY=...   # a SEPARATE project/key
export S4F_AI_BENCHMARK_GROK_API_KEY=...
python -m scripts.kb_benchmark_500
```

Checklist before a bulk run:

- [ ] Benchmark keys belong to a **different provider project** than production. Separate keys on the same project share the same quota and defeat the purpose.
- [ ] `credential_fingerprint` differs from production's.
- [ ] Expected request volume is within the benchmark project's own limits.
- [ ] Production readiness is UP before and after.

## Secret handling rules (unchanged, restated)

* Keys live only in environment variables or a vault — never in code, never committed.
* `server/.env` is git-ignored and is the only file holding a real key.
* `.env.example` carries placeholders only (`gsk_xxxxxxxxxxxxxxxxxxxxxxxxx`).
* Keys are never printed or logged; only fingerprints and presence booleans appear in diagnostics.
* A structural test asserts the exported provider status has no credential-shaped field.

## Limitation, stated honestly

Profiles guarantee that a job *uses* the credentials it was given. They cannot guarantee those
credentials point at a different provider project — that is an operational choice made when the keys
are issued. If a benchmark key is minted in the production project, it shares the production quota
and the isolation is nominal. The fingerprint check surfaces reuse of the *same key*; it cannot
detect two distinct keys drawn from one project.
