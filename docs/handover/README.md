# Project Handover Package — RC1

Everything an incoming team needs to own, operate, and evolve the platform.

## 1. What this is
Skills4Future AI Chat Agent — enterprise RAG assistant (grounded-or-abstain). Monorepo:
`server/` (FastAPI + AI runtime), `client/` (Next.js), `evaluation/` (golden dataset + gates),
`docs/` (frozen architecture + guides), `scripts/` (arch-check, release/validation tooling).

## 2. Start here
- Architecture: `docs/architecture/README.md` (SRS→ARB, frozen v1.0).
- Repository map: `docs/repository-guide.md`.
- Environment setup: `docs/environment-guide.md` + `scripts/bootstrap.*`.
- Run: `make setup && make dev`; `uvicorn app.main:app` (server), `npm run dev` (client).

## 3. Operate
- Runbooks: `docs/runbooks/` (local-dev, incident-response, recovery, operations).
- Release: `docs/RELEASE-GUIDE.md` + `docs/release/*` (checklists, matrices, Go/No-Go).
- CI: `.github/workflows/` (ci, security, branch-validation, release-gate).

## 4. Verify anytime
- `python scripts/arch_check.py` — architecture invariants.
- `python scripts/final_validation.py` — offline gate suite.
- `python scripts/make_release_manifest.py` — regenerate RC manifests.

## 5. Owning teams (RACI summary)
See `OPERATIONAL-RESPONSIBILITIES.md`.

## 6. Evolve
See `MAINTENANCE-GUIDE.md` + `FUTURE-ROADMAP.md`. Architecture is frozen — changes require an ACR
+ ARB re-review (ARB §18).

## 7. Knowledge transfer
Complete `KT-CHECKLIST.md` with the incoming team.
