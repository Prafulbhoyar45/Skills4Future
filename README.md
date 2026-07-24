# Skills4Future AI Chat Agent

> Enterprise, multilingual, **Retrieval-Augmented Generation (RAG)** assistant that answers **only** from an approved knowledge base — **grounded-or-abstain, citation-required, no hallucination**.

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)](.github/workflows/ci.yml)
[![Architecture](https://img.shields.io/badge/architecture-frozen%20v1.0-informational)](docs/architecture/README.md)
[![Phase](https://img.shields.io/badge/phase-2.1%20Foundation-green)](docs/README.md)

---

## What this repository is

This is the **engineering platform** for the Skills4Future AI Chat Agent. The architecture is **frozen at v1.0** and approved by the Enterprise Architecture Review Board (ARB). All implementation follows the eight approved documents exactly and does **not** redesign them.

| Doc | Scope | Location |
|-----|-------|----------|
| SRS | What the system must do | `docs/architecture/` |
| HLD | Structural design | `docs/architecture/` |
| LLD | Module contracts, folder structure | `docs/architecture/` |
| EDD | Persistence & provenance | `docs/architecture/` |
| AICD | API & interface contracts | `docs/architecture/` |
| SIDA | Security, infra & DevOps | `docs/architecture/` |
| AIEO | AI evaluation, safety & MLOps | `docs/architecture/` |
| ARB | Final sign-off & freeze | `docs/architecture/` |

> **Architecture is frozen.** Changes require an Architecture Change Request (ACR) → ARB re-review. See [ARB freeze statement](docs/architecture/README.md) and [ADR process](docs/adr/README.md).

## Current phase — 2.1 Foundation

This phase establishes the production-ready engineering platform **only**. There is intentionally **no** business logic, database schema, AI pipeline, API endpoint, or frontend page yet. See the [Phase 2.1 exit report](docs/PHASE-2.1-EXIT-REPORT.md).

## Architecture at a glance

```
Client (Next.js)  →  Server (FastAPI)  →  AI Layer (LangGraph)  →  Knowledge Base (PostgreSQL + pgvector)
```

Core invariant (upheld at every layer): **grounded-or-abstain with citation and provenance**.

## Repository layout (top level)

```
skills4future-chat-agent/
├── client/            # Next.js frontend (independent deploy)      — LLD §2.2
├── server/            # FastAPI backend + AI + workers             — LLD §2.3
├── shared-contracts/  # Generated API/DTO types (client↔server)    — LLD §2 / AICD §1
├── infrastructure/    # IaC & platform manifests                   — SIDA
├── config/            # Env-layered non-secret config              — LLD §9
├── docs/              # Architecture, guides, ADRs, runbooks
├── scripts/           # Bootstrap & dev automation                 — SIDA §15
├── tests/             # Cross-cutting / e2e / contract suites
├── deployment/        # CI/CD & environment promotion              — SIDA §8
└── evaluation/        # Golden datasets & AI eval harness          — AIEO §6
```

Each folder contains a `README.md` explaining its purpose and the phase that will populate it.

## Quick start (one command)

Prerequisites: **Git**, **Docker Desktop**, **Node 20 LTS**, **Python 3.12**. See the [Environment Guide](docs/environment-guide.md).

**Windows (PowerShell):**
```powershell
./scripts/bootstrap.ps1
```

**macOS / Linux (bash):**
```bash
./scripts/bootstrap.sh
```

Or via Make:
```bash
make setup      # install everything
make dev        # start the local platform (Postgres/pgvector + Redis + app shells)
make check      # run all quality gates locally (lint, format, type, test)
```

After setup, a new developer can clone → run one command → start the environment → pass all quality checks. See the [Developer Guide](docs/developer-guide.md).

## Engineering standards

- **Clean/Hexagonal architecture**, dependency inversion, no circular deps (LLD §8, §17).
- **Contract-first** development against `shared-contracts/` (AICD §1).
- **Conventional Commits** + pre-commit gates (this repo, §10).
- **Grounded-or-abstain** invariant is non-negotiable across all future phases.

See [Coding Standards](docs/coding-standards.md) and [CONTRIBUTING](CONTRIBUTING.md).

## Security

Never commit secrets. Secrets live in a vault (SIDA §5). Report vulnerabilities per [SECURITY.md](SECURITY.md).

## License

Proprietary — see [LICENSE](LICENSE). Final license terms are an open item (ARB Open Issues Register). **[TBC]**

---

_Phase 2.1 · Architecture frozen v1.0 · This README is the entry point for all new engineers._
