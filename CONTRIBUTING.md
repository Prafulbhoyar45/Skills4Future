# Contributing to Skills4Future AI Chat Agent

Thank you for contributing. This project follows a **frozen, ARB-approved architecture**. Contributions **implement** the architecture; they do not redesign it.

> Any change to a frozen architecture decision requires an **Architecture Change Request (ACR)** and ARB re-review (ARB §18). See [ADR process](docs/adr/README.md).

## Golden rules

1. **Never break the core invariant:** grounded-or-abstain, citation-required, no hallucination.
2. **Never commit secrets.** Use `.env` (git-ignored) locally and the vault in CI/prod (SIDA §5).
3. **Contract-first:** changes to client↔server behavior update `shared-contracts/` first (AICD §1).
4. **No circular dependencies;** respect layer boundaries (LLD §8). CI enforces this.
5. **Every PR is green:** lint, format, type-check, tests, security scans (this repo, §12).

## Branch strategy

| Branch | Purpose | Protected |
|--------|---------|-----------|
| `main` | Production-ready, release-tagged | ✅ |
| `develop` | Integration branch for the next release | ✅ |
| `feature/<ticket>-<slug>` | New work off `develop` | — |
| `release/<version>` | Stabilization before `main` | ✅ |
| `hotfix/<version>` | Urgent prod fix off `main` | ✅ |

Flow: `feature/*` → `develop` → `release/*` → `main`. Hotfixes: `hotfix/*` → `main` (+ back-merge to `develop`).

See [Branch Strategy](docs/branch-strategy.md) for protection rules and merge/versioning policy.

## Commit conventions — Conventional Commits

```
<type>(<scope>): <subject>
```

**Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
**Scopes (examples):** `client`, `server`, `ai`, `db`, `infra`, `ci`, `docs`, `contracts`.

Examples:
- `feat(server): add structured logging correlation-id middleware`
- `ci(infra): add dependency scanning workflow`

Commit messages are validated by `commitlint` in the pre-commit hook and in CI.

## Pull request workflow

1. Branch from `develop` (or `main` for hotfixes).
2. Keep PRs small and focused; fill in the [PR template](.github/pull_request_template.md).
3. Ensure `make check` passes locally before pushing.
4. At least **1–2 reviews** required; security-sensitive paths require security review (SIDA §7).
5. All CI gates green; no bypass without a documented waiver.
6. Squash-merge to keep history linear (see merge strategy).

## Local quality gate

```bash
make check      # lint + format-check + type-check + tests (server & client)
make fix        # auto-fix formatting & lint where possible
```

Pre-commit hooks run a subset automatically. Install them once:

```bash
make hooks      # installs pre-commit + commitlint hooks
```

## Code of Conduct

All contributors must follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Phase discipline

We implement the roadmap phase by phase (ARB §13). Do not implement out-of-phase scope. The current phase is documented in [docs/README.md](docs/README.md).
