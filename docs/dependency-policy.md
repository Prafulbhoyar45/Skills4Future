# Dependency Management Policy

Implements the dependency posture from SIDA §7 (DevSecOps) and LLD §16.

## Pinning

- **Python:** exact version pins in `server/pyproject.toml` (`==`). A lockfile is
  produced in CI (`pip-compile`/`pip freeze` artifact) for reproducible installs.
- **Node:** exact versions in `client/package.json` + committed `package-lock.json`
  (`npm ci` in CI for deterministic installs).

Rationale: reproducible builds and controlled supply chain (SIDA §7). No floating
ranges in production dependencies.

## Update policy

- **Dependabot** proposes updates weekly (`.github/dependabot.yml`) for pip, npm,
  GitHub Actions, and Docker base images.
- Security patches (high/critical) are prioritized and may bypass the weekly cadence.
- Updates go through the normal PR + CI gate (no direct pushes).
- Major upgrades require review of breaking changes and, if they touch an approved
  technology decision, an ACR (ARB §18).

## License policy

- Permissive licenses (MIT, BSD, Apache-2.0, ISC) are pre-approved.
- Copyleft (GPL/AGPL) requires explicit legal review before adoption.
- A license scan runs in CI (SIDA §7); violations fail the build.
- The project's own license is proprietary (see `LICENSE`) pending final ratification **[TBC]**.

## Security policy

- **SCA scanning:** `pip-audit` (Python) and `npm audit` (Node) run in CI (`security.yml`).
- **Container scanning:** base images scanned before publish (Container phase).
- **SBOM:** generated per build and stored as a CI artifact (stub in Phase 2.1).
- Vulnerable dependencies with no fix are risk-accepted only with a documented waiver.

## RESERVED dependencies (not installed in Phase 2.1)

Declared for planning/pinning visibility in `server/pyproject.toml` comments and here.
They are added only in their owning phase to keep the foundation minimal and buildable:

| Library group | Owning phase | Reference |
|---------------|--------------|-----------|
| FastAPI, uvicorn, httpx | Backend/API | AICD |
| SQLAlchemy, asyncpg, alembic, pgvector | Database | EDD |
| langgraph, langchain | AI Layer | LLD §6, AIEO |
| shadcn/ui components | Frontend | HLD §4 |
