# Engineering Scorecard

**Date:** 2026-07-24 · Independent post-production engineering audit. Read-only: no code, schema, prompt, embedding, retrieval or frontend behaviour was modified. Every figure is execution output.

## Audit areas

| # | Area | Score | Evidence |
|---|------|:----:|----------|
| 1 | Software Architecture | **8.5** | 0 upward dependencies; AI layer framework-free; 9 modules / 13,892 LOC; new connector = 3 files. −: direct infrastructure imports (27 files), docstring/reality gap |
| 2 | Code Quality | **5.5** | **337 ruff violations** vs the project's own config; **117 mypy errors / 47 of 223 files**; 15 dead imports; 44 stale `noqa`. +: excellent docstrings, consistent naming |
| 3 | Security | **5.0** | **9 vulnerable packages** (pyjwt, starlette, langgraph stack) + **frontend 1 critical / 2 high**. +: 0 hardcoded secrets, PBKDF2 240k, RBAC, JWT prod fail-fast, runtime injection enforcement |
| 4 | RAG Quality | **8.0** | acc@1 75.4% / acc@3 91.2%; citations **65/65 valid**; grounded-or-abstain held under outage; multilingual 5/5 in-script; 0 empty/malformed chunks, 0 HTML leakage |
| 5 | Knowledge Engineering | **8.5** | immutable versioning verified (v1 intact at 204 chunks while v2 active); rollback documented; per-folder metadata/manifests; quarantine with audit trail; pre-embedding near-dup detection |
| 6 | Database | **7.0** | schema reproducible on a clean DB (34 tables); pool tuned (10/20/30s/1800s/pre-ping/30s statement timeout). −: **HNSW `idx_scan = 0`** |
| 7 | Backend | **8.0** | versioned API, strict Pydantic (`extra="forbid"`), DI, middleware stack, structured JSON logs, live/ready probes. −: shallow health, exception swallowing |
| 8 | Frontend | **6.0** | SSE streaming with 401 re-auth, citations, error boundary, 13/13 tests, 0 TS errors. −: **4 aria-\* / 7 role=**, no E2E |
| 9 | Testing | **6.0** | 144 backend tests, coverage **70.68%** (gate 70). −: **132 unit / 0 E2E**, no mutation testing, thin frontend suite |
| 10 | Performance | **7.0** | 20 concurrent requests / 458 ms; 165 MB RSS; retrieval 46 ms; E2E 0.9–2.6 s. −: latency is seq-scan-based; **no load testing** |
| 11 | Observability | **5.0** | structured logs with correlation/trace ids; live+ready probes; admin metrics JSON. −: **no exporter, dashboards, alerts or SLOs**; OTel optional |
| 12 | Reliability | **6.0** | retries + timeouts + provider fallback; degrades to abstention not hallucination; immutable rollback. −: **no circuit breaker despite docs**; no DR plan |
| 13 | DevOps | **6.5** | VCS + tags (`v1.0.0-rc2/rc3`), 944 files, secrets excluded; CI/CODEOWNERS/dependabot; reproducible migrations; Dockerfiles + compose. −: **CI never green**, no branch protection |
| 14 | Documentation | **8.5** | 211 markdown docs, administrator guide, live OpenAPI. −: only **2 ADRs**, thin runbooks |

## Aggregate scores

| Dimension | Score |
|-----------|:----:|
| **Engineering Quality** | **6.4** |
| **Architecture Quality** | **8.5** |
| **Security** | **5.0** |
| **Reliability** | **6.0** |
| **Maintainability** | **7.0** |
| **Scalability** | **6.5** |
| **Operational Excellence** | **5.5** |
| **Documentation** | **8.5** |
| **Developer Experience** | **7.0** |
| **OVERALL ENTERPRISE SCORE** | **6.8 / 10** |

## Why not 🌟 WORLD-CLASS or 🏆 ENTERPRISE CERTIFIED
World-class requires every score to be evidence-backed **and strong**. Three areas measure at or
below 6.0 (Security 5.0, Observability 5.0, Code Quality 5.5, Reliability 6.0), and two **critical**
supply-chain findings are open. The architecture deserves high marks; the operational envelope does not.
