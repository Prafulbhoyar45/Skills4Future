# ADR-0001: Repository & tooling baseline (Phase 2.1)

- **Status:** Accepted
- **Date:** 2026-07-17
- **Deciders:** Platform Engineering, Tech Lead
- **Architecture references:** LLD §2, §9, §10, §11, §16, §17; AICD §12; SIDA §5, §7, §8, §15

## Context

Phase 2.1 establishes the engineering platform for the frozen architecture. We need
concrete tool choices that realize the approved standards without introducing new
architecture or out-of-phase implementation.

## Decision

- **Monorepo** with independently deployable `client/` and `server/` and a shared
  `shared-contracts/` package (LLD §2, AICD §1) — matches independent-deploy (HLD/SIDA §8).
- **Python:** Ruff (lint+format+imports+security), mypy `--strict`, pytest+coverage;
  exact-pinned deps in `pyproject.toml` (SIDA §7).
- **Node/TS:** ESLint (flat) + Prettier + tsc strict + Vitest; exact-pinned deps +
  `package-lock.json` with `npm ci`.
- **Config:** pydantic-settings typed loader, fail-fast, `S4F_`-prefixed env, feature
  flags default OFF (LLD §9).
- **Logging:** `python-json-logger` with nine channels + correlation/trace context +
  PII redaction (LLD §10).
- **Errors:** typed `AppError` hierarchy + canonical `ErrorEnvelope` (LLD §11 / AICD §12).
- **Quality gates:** pre-commit (gitleaks, ruff, conventional-commits) + GitHub Actions
  (CI, security, branch-validation). **No deployment** yet.
- **Local platform:** Docker Compose with `pgvector/pgvector:pg16` + `redis:7` (SIDA §3);
  no schema/migrations (DB phase).

## Alternatives considered

- **Polyrepo** — rejected: harder to keep client/server contracts in lockstep in early phases.
- **Poetry / PDM** vs. pip+pyproject — chose pip+pyproject for minimal surface; can revisit.
- **Flake8+Black+isort** vs. Ruff — chose Ruff (single fast tool covering all three).

## Consequences

- Positive: reproducible builds, one-command setup, green CI, clean layer seams, no
  secrets in repo.
- Trade-offs: contributors install both Python and Node toolchains; monorepo requires
  path-scoped CI (already implemented).
- Follow-ups: `arch-check` dependency-cycle fitness test lands with the Backend phase
  (LLD §8); lockfiles committed as real deps are added.

## Compliance

Preserves the grounded-or-abstain invariant (no runtime behavior implemented yet) and
alters **no** frozen architecture decision. Pure implementation of approved standards.
