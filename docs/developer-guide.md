# Developer Guide

Day-to-day workflow for engineers (SIDA §15, CONTRIBUTING.md).

## The loop

```
1. git checkout develop && git pull
2. git checkout -b feature/<ticket>-<slug>
3. ...code (implement the frozen architecture; do not redesign)...
4. make check           # lint, format, type, tests — must be green
5. git commit           # Conventional Commits (hook-validated)
6. push + open PR       # fill the PR template; CI must pass; get review
```

## Commands

| Command | Does |
|---------|------|
| `make setup` | One-time full setup (server + client + hooks) |
| `make dev` | Start local datastores |
| `make check` | Run all quality gates |
| `make fix` | Auto-fix formatting/lint |
| `make server-check` / `make client-check` | Per-tier gates |
| `make hooks` | Install git hooks |

VS Code users: use **Tasks: Run Task → check (all)** and the **Run and Debug**
launch configs (`.vscode/`).

## Where things go (LLD §2)

- Cross-cutting server foundation: `server/app/{config,logging,exceptions}` ✅ exists.
- Business/domain/AI/API/infra: `server/app/…` — implement in the owning phase.
- Frontend: `client/app`, `client/components`, `client/services` — Frontend phase.
- Shared DTO/API types: `shared-contracts/` — never redefine DTOs locally.

See the [Repository Guide](repository-guide.md) and [Coding Standards](coding-standards.md).

## Rules that CI enforces

- Lint/format/type clean (Ruff+mypy / ESLint+Prettier+tsc).
- Tests pass; coverage floor met.
- No secrets (gitleaks); dependencies audited (pip-audit / npm audit).
- Branch name + commit messages valid.

## Golden invariant

Everything you build must preserve **grounded-or-abstain, citation-required, no
hallucination**. If a change appears to require weakening it, stop — that needs an
ACR and ARB review (ARB §18).

## Phase discipline

Only implement the current roadmap phase (see [docs/README.md](README.md)).
Out-of-phase scope is rejected in review.
