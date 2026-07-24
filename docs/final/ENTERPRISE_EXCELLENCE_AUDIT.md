# Enterprise Engineering Excellence Audit

**Date:** 2026-07-24 · Independent post-production engineering audit. Read-only: no code, schema, prompt, embedding, retrieval or frontend behaviour was modified. Every figure is execution output.

# VERDICT: ⚠ **READY WITH CONDITIONS**

This is a **downgrade from the RC3 certification (✅ PRODUCTION READY)**, driven by **new evidence
that had never been gathered before**: dependency vulnerability scanning. The application's own code
is well-engineered; its **supply chain is not currently safe for enterprise deployment**.

## Critical findings (block enterprise certification)

### C-1 — 9 vulnerable Python packages, including the authentication and HTTP layers
`pip-audit` output:
```
pyjwt         2.10.1  PYSEC-2026-176    -> 2.12.1     (JWT signing/validation)
starlette     0.41.3  PYSEC-2026-161/248/249/1941/1942/2280/2281 (ASGI layer under FastAPI)
langgraph, langgraph-checkpoint, langgraph-sdk, langchain-core, langsmith, pytest, pip
```
**Impact:** unpatched CVEs in the token library that gates all authentication and in the HTTP layer
that terminates every request; the entire orchestration stack is also affected.
**Recommendation:** patch to fixed versions, re-run the suite, re-tag. **Effort:** 1–3 days
(pinned versions; regression risk is real and must be tested). **Priority:** P0.

### C-2 — Frontend: 1 critical + 2 high vulnerabilities in production dependencies
`npm audit --omit=dev` → `3 vulnerabilities (2 high, 1 critical)` (`sharp` / `next` chain; fix
requires `next@15.5.21`, outside the current range).
**Impact:** exploitable image-processing/framework paths in the shipped client.
**Recommendation:** controlled upgrade of Next.js + `sharp` with visual/interaction regression.
**Effort:** 2–4 days. **Priority:** P0.

## High findings

### H-1 — The HNSW vector index has never been used
```
pg_stat_user_indexes: ix_embeddings_vector_hnsw  idx_scan = 0
EXPLAIN ANALYZE -> Seq Scan on embeddings (335 rows) + top-N heapsort
```
**Impact:** every "46 ms ANN latency" figure reported across RC1–RC3 is a **brute-force sequential
scan**, not indexed ANN. The vector index — the core scalability asset — is **unproven**. At 335
vectors this is correct planner behaviour; at 10⁵–10⁶ vectors the untested index path becomes the
hot path. **Recommendation:** benchmark at representative scale (≥100k vectors) and validate recall
and latency with the index engaged. **Effort:** 2–3 days. **Priority:** P1.

### H-2 — Circuit breaking is documented but not implemented
`ProviderRouter` docstring: *"manages the fallback chain + circuit-breaking (LLD §11)"*. There is no
breaker: no state machine, thresholds, failure counters or half-open probing; `generate()` simply
iterates the chain and catches exceptions.
**Evidence of impact:** during a Groq incident this audit recorded **30 × HTTP 429** and abstentions
taking **~4.4 s each** — every request paid the full retry+timeout cost of the whole chain.
**Recommendation:** implement the documented breaker (fail fast while open). **Effort:** 2–3 days.
**Priority:** P1.

### H-3 — CI defines the right gates but the codebase fails them
`.github/workflows/ci.yml` runs `ruff check`, `ruff format --check`, `mypy app`, `pytest+coverage`.
Measured today: **ruff 337 violations** against the project's own configured rule set, **mypy 117
errors across 47 of 223 files**. Tests and coverage pass (144 passed, 70.68%).
**Impact:** the pipeline has never run green; two of four quality gates would fail on first push.
**Recommendation:** burn down lint/type debt (178 of 337 are auto-fixable) before enabling required
checks. **Effort:** 3–5 days. **Priority:** P1.

### H-4 — No end-to-end tests
132 `@pytest.mark.unit`, 14 DB-gated, **0 E2E/browser tests** (the only Playwright scripts are audit
tooling, not product tests). Frontend has 13 unit tests.
**Impact:** no automated proof that login → chat → stream → citation render works end to end; every
such regression this programme found (RBAC nav loss, SSE 401 handling) was found manually.
**Recommendation:** add ~6 Playwright journeys against docker-compose. **Effort:** 3–5 days. **Priority:** P1.

## Medium findings

| ID | Finding | Evidence | Impact | Effort |
|----|---------|----------|--------|:------:|
| M-1 | Observability is not production-grade | metrics exist only as an in-process registry + admin JSON endpoint; **no Prometheus exporter, no dashboards, no alert rules, no SLOs**; OTel optional | incidents are undetectable without log spelunking | 1–2 wks |
| M-2 | DB password default ungated in production | `settings.py:86 password = "s4f_local_dev"`; the RC2 fail-fast validator covers **only** `jwt_secret` | a missing env var yields a known DB credential | hours |
| M-3 | Indirect prompt injection unmitigated | RC3 screens the **user query** only; retrieved document content is defended solely by prompt delimiting | poisoned source document could steer answers | 1–2 wks |
| M-4 | Health checks are shallow | `/health` reports only `configuration` + `database`; no provider or vector-store component | orchestrators cannot detect LLM/vector outage | hours |
| M-5 | Dead code and stale suppressions | 15 `F401` unused imports; **44 `RUF100` unused `noqa`** | suppressions outlive their cause; hides real issues | 1 day |
| M-6 | No disaster-recovery evidence | no backup/restore procedure or rehearsal in 211 docs; KB immutability helps but is not a DR plan | RTO/RPO undefined | 1 wk |
| M-7 | Frontend accessibility is thin | **4 distinct `aria-*` attributes and 7 `role=` usages** across the entire UI; `jest-axe` present in 2 test files | WCAG conformance unproven | 1–2 wks |
| M-8 | Exception swallowing without diagnostics | `nodes.py:97` logs `ai.retrieval.failed` with **no exception detail** | root-cause analysis required manual reproduction (cost real time in this programme) | hours |
| M-9 | Only 2 ADRs for a system of this size | 211 docs are largely phase exit reports | design rationale is not durably captured | ongoing |

## Low / Informational

| ID | Finding |
|----|---------|
| L-1 | `pool_pre_ping` is `True` by default but disabled in the runtime env (Windows workaround) — config drift between code default and operation |
| L-2 | Reranker is a `HeuristicReranker`, not a cross-encoder — acceptable, but caps retrieval precision |
| L-3 | JWT is HS256 (symmetric); RS256/OIDC is a documented but unimplemented seam |
| L-4 | 27 files in `ai`/`knowledge` import `app.infrastructure` directly rather than through ports |
| I-1 | Structured JSON logging with `correlation_id`/`trace_id` is genuinely excellent and above typical |
| I-2 | Immutable KB versioning with verified rollback (v1 intact at 204 chunks while v2 serves) is above typical |
| I-3 | 20 concurrent requests served in 458 ms; 165 MB RSS — efficient footprint |

## Benchmark — engineering maturity (not features)

| Dimension | This platform vs Copilot / Azure AI Search / Bedrock KB / Vertex AI Search / OpenAI Enterprise |
|-----------|-----------------------------------------------------------------------------------------------|
| Layering & dependency discipline | **Above par** — AI core imports no web framework; zero upward dependencies |
| Grounding & abstention integrity | **Above par** — abstains under provider outage rather than fabricating; verified |
| Citation verifiability | **Above par** — 65/65 DB-verified; most reference implementations never verify citations |
| Immutable KB versioning + rollback | **At par** with managed services |
| **Supply-chain security** | **Below par** — managed services patch CVEs continuously; 9 vulnerable packages here |
| **Vector index validation** | **Below par** — index never exercised; managed services publish recall/latency at scale |
| **Observability** | **Below par** — no exporter, dashboards or alerts; all comparators ship first-class telemetry |
| **Test pyramid** | **Below par** — no E2E; comparators gate releases on end-to-end suites |
| **Reliability engineering** | **Below par** — no circuit breaker despite documentation claiming one |
| Documentation volume | **Above par** (211 docs) but **below par** on ADRs and runbooks |

**Summary:** the *architecture and grounding engineering* would pass review at any of these
organisations. The *operational envelope* — supply chain, telemetry, E2E verification, resilience
patterns — would not.

## Path to 🏆 ENTERPRISE CERTIFIED
1. Patch all 9 Python CVEs + 3 frontend vulnerabilities; re-run suite (**P0**).
2. Benchmark HNSW at ≥100k vectors; prove indexed ANN recall/latency (**P1**).
3. Implement the documented circuit breaker (**P1**).
4. Green the CI pipeline: 337 lint + 117 type errors (**P1**).
5. Add E2E journeys (**P1**).
6. Ship Prometheus exporter + dashboards + alert rules + SLOs (**P2**).
