# Release Guide

## Cut an RC
1. Ensure `release-gate.yml` is green (arch + eval + server + client + security).
2. `python scripts/make_release_manifest.py` → `release/RC1/` (version/dependency/SBOM/checksums).
3. `python scripts/final_validation.py` → `FINAL-VALIDATION-REPORT.json`.
4. Tag `vX.Y.Z-rc1` on `release/*`; attach `release/RC1/*` + `RELEASE-NOTES.md`.

## Promote to production (after Go)
1. Close all governance blockers (Decision Log): minors/privacy, provider DPAs, thresholds (OI-3),
   embedding model (OI-8), languages (OI-1), SLAs/RPO-RTO, retention, residency.
2. Ratify + encode thresholds; expand + approve golden dataset; run **live** release gate → must pass.
3. Deploy: DB migrate → server (blue/green) → client; smoke test (`/health/ready` + golden query).
4. Sign Go/No-Go; monitor error budget + abstention-rate; keep rollback ready.

## Versioning
SemVer; API URI major `/api/v1`. See `docs/VERSION-HISTORY.md` and `CHANGELOG.md`.
