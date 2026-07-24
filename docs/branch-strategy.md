# Branch Strategy, Merge & Versioning

Implements the git strategy from SIDA §7 (trunk-friendly GitFlow variant) and the
branch protection posture from SIDA §7 / ARB §18.

## Branches

| Branch | Purpose | Base | Merges into | Protected |
|--------|---------|------|-------------|-----------|
| `main` | Production-ready, release-tagged | — | — | ✅ |
| `develop` | Integration for the next release | `main` | `release/*` | ✅ |
| `feature/<ticket>-<slug>` | New work | `develop` | `develop` | — |
| `release/<x.y.z>` | Stabilization / hardening | `develop` | `main` + back to `develop` | ✅ |
| `hotfix/<x.y.z>` | Urgent production fix | `main` | `main` + back to `develop` | ✅ |

```
feature/* ──▶ develop ──▶ release/x.y.z ──▶ main ──(tag vX.Y.Z)
                                   │                 ▲
hotfix/x.y.z ──────────────────────┼─────────────────┘
                                   └──(back-merge)──▶ develop
```

## Branch protection (recommended settings)

Configure on `main`, `develop`, `release/*`, `hotfix/*`:

- ✅ Require pull request before merging (no direct pushes).
- ✅ Require **1–2 approving reviews**; require review from **CODEOWNERS**.
- ✅ Require status checks to pass: `lint`, `format`, `type-check`, `unit-tests`,
  `dependency-scan`, `security-scan`, `branch-validation`.
- ✅ Require branches to be up to date before merging.
- ✅ Require **signed commits** (recommended, SIDA §7).
- ✅ Require linear history.
- ✅ Dismiss stale approvals on new commits.
- 🚫 Do not allow force-push or deletion of protected branches.
- ✅ Include administrators (no bypass — SIDA §7 "no bypass without waiver").

> These are **recommendations** applied in the platform settings — GitHub branch
> protection is configured in repo settings, not in code. Documented here so the
> configuration is reviewable and reproducible.

## Merge strategy

- **`feature/* → develop`:** **Squash merge** (one logical change = one commit; clean history).
- **`release/* → main`:** **Merge commit** (preserves the release boundary), then **tag**.
- **`hotfix/* → main`:** Merge commit + tag; **back-merge** to `develop` immediately.

## Versioning — Semantic Versioning (SemVer)

`MAJOR.MINOR.PATCH` (https://semver.org):

- **MAJOR** — breaking API/contract change (requires AICD major bump + governance, AICD §17).
- **MINOR** — backward-compatible feature (additive; tolerant-reader safe).
- **PATCH** — backward-compatible fix.

Releases are tagged on `main` (`vX.Y.Z`) and recorded in [CHANGELOG.md](../CHANGELOG.md).
The API URI major version (`/api/v1`) tracks the API contract major, independent of
the repository SemVer (AICD §1.4).

## Commit conventions

Conventional Commits, enforced by `commitlint` (pre-commit + CI). See [CONTRIBUTING](../CONTRIBUTING.md).
