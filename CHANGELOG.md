# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Phase 3.4 — Production Deployment & Go-Live Package** (operations only; no code changes)
  - Full operations package (`docs/phase-3.4/`, 9 guides): Deployment, Production Runbook, Operations
    Manual, Monitoring, Incident Response, Backup/Restore+DR, Security, Go-Live Checklist, Knowledge Ops.
  - Sign-off set: Production Readiness (**CONDITIONAL GO**), Go-Live Report, Architecture Compliance
    (**arch_check PASSED**), Operations Handover, Project Completion Report.
  - Production config template `deploy/.env.production.example` (secrets vault-referenced; only `*.example` committed).
  - Infra provisioning + pipeline execution + retrieval eval + performance measurement delivered as
    **reproducible runbooks with record-on-execution placeholders — no fabricated metrics** (this env
    has no DB stack/cloud/provider keys; `register` halts at `import sqlalchemy`, documented honestly).
- **Phase 3.3 — Live Knowledge Population & Operational Validation** (operate the platform)
  - Real crawl of https://skills4future.in/ → **KB v1.0 content: 16 documents** (22,133 words, 0 HTML
    leakage, 24 tables), all checksum-verified and **byte-for-byte deterministic** across two crawls.
  - Verified operational properties on real data: dedup (1 near-dup removed), incremental change
    detection (0 re-index when unchanged), checkpoint resume; Phase 3.2 `manifest_reader` consumes the
    real store with 0 rejects. Deliverables in `docs/phase-3.3/` (manifest, 5 reports, runbook, release notes).
  - Vector publish + retrieval eval delivered as runbook (needs DB+provider); Step 5 also needs a
    KB-v1.0-bound golden set (existing golden uses placeholder doc-ids). No invented metrics.

### Fixed
- **S4F-EXTRACT-01** (Phase 3.1 parser, user-authorized hotfix) — the existing website extractor
  yielded **0 documents** from the real skills4future.in because (a) the boilerplate class/id regex
  matched keywords as **substrings** (`ad` inside `animate__animated`/`fadeInUp`, `header` inside
  utility classes), flagging content wrappers as boilerplate; and (b) the skip-depth counter
  incremented on HTML **void elements** (`<img>`/`<input>`/`<br>`…), leaking skip state (final depth
  20) and swallowing the rest of the page. Fix: match whole class/id tokens (separators + camelCase),
  same keyword set; void tags no longer nest the skip counter. Clean-markup regression passes;
  arch_check green; post-fix crawl yields 16 documents.

- **Phase 3.2 — Enterprise Knowledge Registration, Embedding & Vector Indexing** (new loader;
  NO duplicate implementations, NO existing module modified)
  - Loader subsystem (`server/app/ingestion/loader/`, 12 modules) that consumes Phase 3.1 output
    (`document_manifest.json` + `content.md` + `metadata.json`) and drives the FROZEN services through
    manifest→register→approve→KB-version→chunk→embed→store-vectors→verify-index→publish.
  - Thin orchestration only: `RegistrationLoader→DocumentRegistrationService`,
    `ApprovalLoader→ApprovalService`, `ChunkLoader→FixedSizeChunkStrategy`,
    `EmbeddingLoader→EmbeddingService`, `VerificationLoader→IndexManager`,
    `PublicationLoader→KnowledgeRepository` (immutable version activate/archive).
  - Offline core: manifest reader (checksum/path/metadata/connector-version validation, tamper
    rejection), incremental change detection (new/changed/unchanged/deleted), checkpoint resume, metrics.
  - Gated publish (all approved + chunks==embeddings + verification OK) flips only `is_active`, so the
    unchanged AI Runtime retriever serves newly published knowledge — **no code changes**.
  - CLI extended additively: `register|approve|embed|index|publish|verify` (Phase 3.1 subcommands
    untouched). Offline tests **6/6 pass**; DB-guarded full-pipeline test runs in CI
    (`S4F_RUN_DB_TESTS=true`). 8 loader guides + Phase 3.2 exit report. `arch_check.py` — **green**.
- **Phase 3.1 — Enterprise Knowledge Ingestion Framework** (new subsystem; NO AI/embeddings)
  - Generic connector framework (`server/app/ingestion/`, 30 modules): `Connector` ABC (11-stage
    contract), pipeline orchestrator (discover→download→extract→clean→normalize→metadata→validate
    →deduplicate→store), storage (re-indexable bundles + crawl state), five manifest builders.
  - Website connector for https://skills4future.in/ — domain-scoped, canonical URLs, page-type
    classification, auth/PII exclusion, robots-noindex, retries, incremental/resumable crawl.
  - Stdlib HTML extraction (boilerplate-stripping) + normalizer (blocks→clean Markdown), metadata
    inference, deduplication (URL/checksum/content/near-dup), validation.
  - PDF/DOCX/PPT connector placeholders (framework generality); CLI
    (`python -m app.ingestion.cli crawl|resume|dry-run|validate|stats|manifest|clean`).
  - Offline tests (injected fetch, no network) + 7 ingestion guides. Output is immediately
    consumable by the Knowledge Platform (2.4) + Embedding Service (2.5) — no existing module modified.
  - `scripts/arch_check.py` extended is unchanged; it verifies the new module (no cycles, no AI,
    import resolution) — **green**.

### Fixed
- Ingestion import cycle (`website↔connector↔crawler`) via leaf-module imports; logger top-level
  export; Windows-safe connector-id paths; normalizer title de-duplication — all surfaced by arch-check.

## [0.1.0-rc1] — Release Candidate 1

### Added
- **Phase 2.9 — Enterprise Release Readiness & Production Sign-off** (final phase; no code changes)
  - `scripts/make_release_manifest.py` — reproducible RC1 package generator (version/dependency/
    artifact manifests, **SBOM 37 pkgs**, checksums) → `release/RC1/` (**executed, deterministic**).
  - `scripts/final_validation.py` — offline gate runner → `FINAL-VALIDATION-REPORT.json`
    (**executed: 7/7 offline gates PASS**).
  - Governance decision log (every OI dispositioned; hard blockers named).
  - Security / performance / AI-readiness sign-offs (honest CONDITIONAL status).
  - Compliance package: architecture, acceptance, accessibility, privacy, audit, retention,
    traceability matrices.
  - Release documentation: release/support/administrator/end-user guides, version history.
  - Handover package: overview, RACI, maintenance, roadmap, KT checklist.
  - Deployment validation + Production Readiness Report → **CONDITIONAL GO** recommendation.

## [Unreleased]

### Added
- **Phase 2.8 — Enterprise Evaluation, Verification & Production Hardening** (no new features)
  - `scripts/arch_check.py` architecture fitness test (cycles, thin-API, layering, import
    resolution, grounding invariants, frontend-AI-free) — **executed, PASSED**.
  - Golden + regression evaluation datasets (schema, versioned manifests, grounded/abstain/
    multilingual/edge/negative/injection/role-scope/freshness cases).
  - Offline evaluation harness: pure-stdlib scorers (grounded accuracy, citation P/R, hallucination
    rate, two-sided abstention, faithfulness, latency/tokens/cost), thresholds, runner, quality
    gates, release-gate CLI — **executed; gates correctly block a non-performing system**.
  - Scorer unit tests (4/4 pass offline); Phase 2.8 verification test suite.
  - Performance load harness + budgets; reliability provider-outage fallback test.
  - `release-gate.yml` CI aggregating architecture + evaluation + server + client + security gates.
  - RC governance artifacts (RC checklist, architecture-compliance + acceptance-criteria matrices,
    risk register, deployment/rollback checklists, Go/No-Go), security-verification matrix,
    incident/recovery/operations runbooks, user guide, documentation audit.

### Fixed
- arch-check precision: exclude `TYPE_CHECKING`-guarded imports from cycle detection (ORM
  relationship type hints are not runtime cycles).

- **Phase 2.7 — Enterprise Frontend Platform** (Next.js App Router; presentation only, zero AI logic)
  - Design system (shadcn/ui + Tailwind tokens, light/dark) — 18 accessible primitives.
  - App shell: responsive layout, header, role-aware sidebar, footer, error/loading boundaries,
    toast provider, skip-link, WCAG-AA tokens, reduced-motion.
  - Authentication UI (login + dev-token, protected routes, unauthorized/forbidden, 401 session expiry).
  - Chat experience: SSE streaming renderer, message list/composer, citation cards, confidence
    indicator, source panel, history, feedback, retry/cancel/copy/export — all values from the API.
  - Knowledge UI (register/upload, KB versions, document lookup, version history, approval transitions).
  - Read-only Administration UI (health/providers/evaluation/config/flags/metrics/version).
  - API client (auth interceptor, correlation-id, retry, ErrorEnvelope mapping) + SSE client + typed
    services; React Query server-state + Zustand (auth/ui) + token-storage abstraction.
  - Routing (404/500/loading/maintenance, deep-linking, guards); frontend tests + 7 guides.
  - Frontend deps: React Query, Zustand, React Hook Form, Zod, Framer Motion, Radix, lucide, CVA.

- **Phase 2.6 — Enterprise API Layer** (versioned REST + SSE; thin controllers)
  - `app/api/v1/` transport layer over knowledge services (2.4) + `AIOrchestrator` (2.5).
  - Authentication: JWT bearer + API-key validators, `Principal`, scopes; token validation
    (issuance/login deferred). Authorization: `require_permissions`/`require_roles` RBAC guards.
  - Chat APIs (`/chat`, `/chat/stream` SSE, `/chat/feedback`) delegating to `ChatUseCase` →
    `AIOrchestrator`; conversations endpoints; abstention as a 200 outcome.
  - Knowledge APIs (register, upload-init, status, history, approval transition, KB versions)
    delegating to Phase 2.4 services. Admin APIs (config/providers/evaluation/metrics/flags).
  - SSE streaming framework consuming `AnswerResult` (open/token/metadata/citations/confidence/
    cost/done + heartbeat/cancel). Interaction persistence (conversation/messages/citations/
    immutable audit) reusing Phase 2.2 repositories + new `ChatRepository`.
  - Strict Pydantic v2 DTOs reusing the canonical `ErrorEnvelope`; in-process rate limiting
    (429 + headers); OpenAPI tags/operationIds/security schemes; API tests + 7 guides.
  - `pyjwt` dep; JWT/rate-limit settings; v1 routers registered via the framework registry.

- **Phase 2.5 — Enterprise AI Layer Foundation** (internal AI runtime; no public APIs)
  - `app/ai/` (16 subpackages) with the grounded-or-abstain invariant enforced by code gates.
  - Provider abstraction: `LLMProvider`/`EmbeddingProvider` ports, registry, router (fallback),
    factory, Gemini/OpenAI/Claude/Ollama adapters (guarded SDK) + Mock provider.
  - Embedding framework (cache, version metadata, dimension validation, batch, retry).
  - pgvector vector store with **metadata pre-filter before ANN**; retriever framework
    (VectorRetriever; Keyword/Hybrid placeholders) with role/language/lifecycle/version filters.
  - Non-LLM reranking; immutable/hashed/versioned prompt management; windowed conversation memory.
  - LangGraph grounding pipeline (13 nodes) with three abstention gates (grounding, response
    validation, confidence); node failures route to safe abstention.
  - Guardrails (GroundingGate, HallucinationGuard, validators, injection/jailbreak placeholders,
    policy engine, abstention builder); citation generator+resolver; evidence-weighted confidence.
  - Language services, AI evaluation hooks, cost accounting + budget hooks, AI telemetry.
  - `AIOrchestrator` internal facade; AI tests (grounded-or-abstain pipeline + components); 8 guides.
  - Grouped `S4F_AI_*` settings; langgraph/langchain-core deps + opt-in `ai-providers` extra.

- **Phase 2.4 — Enterprise Knowledge Management Foundation** (no AI)
  - `app/knowledge/` bounded context (13 subpackages) built on Phase 2.2 models + Phase 2.3 framework.
  - Storage abstraction: `StorageProvider` port, content-addressed `LocalStorageProvider`,
    `ObjectStorageProvider` placeholder, checksum utilities.
  - Document registration service (validate → checksum → dedup → store → persist → event).
  - Parser framework + normalization (text/HTML working via stdlib; PDF/DOCX/Markdown interfaces).
  - Chunking framework (fixed strategy working; semantic/recursive placeholders) — no embeddings.
  - Metadata value objects; deterministic validators (size/type/checksum/integrity/metadata/schema/duplicate).
  - Version manager (immutable KB/document versions, change tracking, rollback metadata; no publishing).
  - Explicit, audited approval workflow engine + service (maps to frozen lifecycle enum; approval
    records persisted as immutable AuditLog admin-actions — no new tables/enums).
  - Knowledge domain events + dispatcher integration; knowledge workers (registration/validation/version
    working, parsing/normalization placeholders) on the Phase 2.3 worker base (retry/DLQ).
  - Business repositories (Document/DocumentVersion/Knowledge/Chunk/Metadata) + knowledge docs & tests.
  - Grouped `S4F_KB_*` settings; `.knowledge-store/` git-ignored.

- **Phase 2.3 — Enterprise Backend Foundation** (application framework only)
  - FastAPI application factory (`create_app`) + lifespan (fail-fast config, engine dispose).
  - DI foundation: settings/session/Unit-of-Work/generic-repository-factory/logger providers.
  - Middleware: correlation & request ids, structured request logging + timing, security
    headers, body-size limit, CORS, GZip, TrustedHost (no auth middleware).
  - Exception framework mapping all failures to the canonical AICD §12 `ErrorEnvelope`.
  - Health framework: `/api/v1/health`, `/health/live` (+root alias), `/health/ready`
    (503 when down), `/api/v1/version`; pgvector-aware readiness.
  - API versioning (`/api/v1`) + router registry extension point; OpenAPI 3.1 with tags,
    servers, and security-scheme placeholders (not enforced — no auth this phase).
  - Security foundation: enforced headers/CORS/hosts/limits; rate-limit & CSRF placeholders.
  - Worker foundation (base/retry/DLQ/registry/graceful-shutdown) — no concrete workers.
  - Event foundation (domain/integration base + dispatcher + publisher port) — no business events.
  - Observability foundation (metrics registry + tracing hooks with optional OTel seam).
  - Backend documentation set + framework tests (factory/health/middleware/errors/deps/config).
  - Grouped server/security/observability settings; Dockerfile now runs `uvicorn app.main:app`.

- **Phase 2.2 — Enterprise Database Foundation** (persistence layer only, per EDD)
  - Activated database dependencies (SQLAlchemy 2.x, Alembic, psycopg 3, pgvector).
  - Typed `DatabaseSettings` (pooling, statement timeout, replica hook, embedding dim).
  - Declarative `Base` + constraint naming convention; mixins (UUID PK, timestamps,
    soft-delete, version, audit, tenant).
  - 18 enterprise enums; **all 33 EDD entities** with relationships, cascades, and the
    full index strategy (composite, partial, GIN, **HNSW pgvector**).
  - Grounded-or-abstain provenance chain persisted (Message→Citation→Chunk→KB version,
    RetrievalLog, immutable hash-chained AuditLog).
  - Async engine/session/health foundation; generic repositories (Base/Read/Write,
    pagination, sorting, Specification pattern) — no business repositories.
  - Alembic foundation (async env sourcing metadata, extensions migration, strategy docs).
  - Idempotent reference-data seeds (roles, permissions, SRS §9 RBAC map, default
    language, provider registry, config defaults, flags OFF) — no demo users.
  - DB security placeholders (least-privilege roles, RLS enable-list, append-only audit).
  - DB testing foundation (DB-free metadata tests + guarded connection/repository/seed tests).
  - Database documentation set (schema, repository, performance, naming, security, migrations).

- **Phase 2.1 — Enterprise Project Foundation & Engineering Platform**
  - Repository foundation and full folder structure per LLD §2.
  - Project bootstrap docs: README, LICENSE, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, CHANGELOG.
  - Git configuration: `.gitignore`, `.gitattributes`, `.editorconfig`.
  - Branch strategy documentation (main / develop / feature / release / hotfix).
  - Development environment: Node, Python, Docker, VS Code workspace & tooling.
  - Configuration management foundation with typed settings & `.env.example` (LLD §9).
  - Secrets management architecture (SIDA §5) — no secrets in repo.
  - Structured logging foundation with nine channels, correlation & trace IDs (LLD §10).
  - Error handling foundation: exception hierarchy + standard error envelope (LLD §11 / AICD §12).
  - Dependency management with version pinning and update/license/security policy.
  - Code quality tooling: Ruff, Black-compatible formatting, mypy, ESLint, Prettier, pre-commit, commitlint.
  - Testing foundation: pytest + coverage (server), Vitest (client), fixtures & conventions.
  - CI foundation: lint, build, unit tests, dependency scan, security scan, formatting, branch validation (no deploy).
  - Container foundation: dev & prod Dockerfiles, Docker Compose (Postgres/pgvector + Redis), health checks.
  - Documentation foundation: developer/repository/architecture/environment guides, coding standards, ADR directory, runbook structure.
  - Developer experience: one-command bootstrap (PowerShell + bash), Make targets, VS Code tasks & launch configs.
  - Security foundation: dependency & secret scanning, branch-protection recommendations, secure defaults.

### Notes
- Architecture is **frozen at v1.0** (ARB sign-off). No business logic, database schema, AI pipeline, API endpoints, or frontend pages are implemented in this phase — by design.

[Unreleased]: https://example.com/compare/HEAD  <!-- repository URL to be confirmed [TBC] -->
