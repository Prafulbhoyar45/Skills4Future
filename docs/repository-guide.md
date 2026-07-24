# Repository Guide

What every top-level folder is, and the phase that populates it. Structure is
frozen per LLD §2 — do not restructure without an ACR (ARB §18).

```
skills4future-chat-agent/
├── client/            # Next.js frontend (independent deploy)         [LLD §2.2]
│   ├── app/           #   route groups: (auth)(chat)(admin)(analytics)
│   ├── components/    #   ui / chat / admin / analytics / shared
│   ├── hooks context services state lib utils types assets styles config
│   └── tests/         #   client tests
├── server/            # FastAPI backend + AI + workers                [LLD §2.3-2.4]
│   ├── app/
│   │   ├── api/       #     routers, dto, deps            (Backend phase)
│   │   ├── business/  #     use_cases, policies           (Backend phase)
│   │   ├── domain/    #     models, ports, errors         (Backend phase)
│   │   ├── ai/        #     graph nodes, providers, rag…  (AI phase)
│   │   ├── infrastructure/  adapters                      (Backend/DB phase)
│   │   ├── middleware/ observability/ utils/
│   │   ├── config/    #     ✅ typed settings (Phase 2.1)
│   │   ├── logging/   #     ✅ structured logging (Phase 2.1)
│   │   └── exceptions/#     ✅ error hierarchy + envelope (Phase 2.1)
│   ├── workers/       #   ingestion, scheduling           (AI/DB phase)
│   ├── migrations/    #   DB migrations                   (DB phase)
│   └── tests/         #   ✅ foundation smoke tests
├── shared-contracts/  # OpenAPI + generated types + events            [AICD]
├── infrastructure/    # IaC modules / environments / policy           [SIDA]
├── config/            # env-layered non-secret config                 [LLD §9]
├── docs/              # architecture, guides, ADRs, runbooks
├── scripts/           # bootstrap & automation                        [SIDA §15]
├── tests/             # cross-cutting e2e / integration / contract
├── deployment/        # CI/CD & promotion (no deploy in 2.1)          [SIDA §8]
└── evaluation/        # golden datasets & eval harness                [AIEO §6]
```

Legend: ✅ = implemented in Phase 2.1. All other leaf folders are directory markers
(`.gitkeep` / `README.md`) awaiting their owning phase.

## Root files

| File | Purpose |
|------|---------|
| `README.md` | Entry point |
| `Makefile` | Command surface |
| `docker-compose.yml` | Local datastores |
| `.pre-commit-config.yaml` | Local quality/secret hooks |
| `commitlint.config.mjs` | Commit message rules |
| `.editorconfig` `.gitattributes` `.gitignore` | Cross-editor & git hygiene |
| `.nvmrc` `.python-version` | Runtime version pins |
| `LICENSE` `SECURITY.md` `CONTRIBUTING.md` `CODE_OF_CONDUCT.md` `CHANGELOG.md` | Governance |
