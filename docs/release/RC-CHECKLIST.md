# Release Candidate Checklist (Phase 2.8)

## Build & quality
- [ ] `pip install -e ".[dev]"` + `ruff`/`mypy`/`pytest` green (server) — CI
- [ ] `npm ci` + lint/typecheck/test/build green (client) — CI
- [x] `python scripts/arch_check.py` passes (architecture fitness)
- [x] Scorer unit tests pass; release-gate machinery blocks a non-performing system
- [ ] Alembic baseline generated + `alembic upgrade head` on a fresh DB — CI (Postgres service)
- [ ] OpenAPI generated + schema-validated — CI

## AI quality (release gate)
- [ ] Golden dataset expanded per language ([TBC OI-1])
- [ ] Thresholds ratified ([TBC OI-3]) and encoded
- [ ] Embedding model confirmed ([TBC OI-8]); real golden citations
- [ ] Live eval run passes all gates (grounded/citation/hallucination/abstention)

## Security
- [x] Secret scan (gitleaks) + dependency audit (pip-audit/npm audit) in CI
- [x] Injection/jailbreak cases present + guardrails verified
- [ ] Pen-test + provider DPA review before prod (RR4)

## Ops
- [ ] Perf budgets measured in staging (`loadtest.py` + Lighthouse)
- [ ] Restore rehearsal passed; RPO/RTO ratified (RR7)
- [ ] Runbooks reviewed (incident/recovery/operations)

## Governance
- [ ] Minors/privacy policy closed (RR3, blocker)
- [ ] Go/No-Go signed (see template)
