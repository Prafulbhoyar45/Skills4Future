# Technical Debt Register — RC1

**Audit date:** 2026-07-23 · **Board:** external enterprise architecture review · **Method:** read-only inspection + live execution. Every figure is execution output. No code, prompt, schema, API or configuration was modified during this audit.

| ID | Debt | Area | Severity | Effort | Interest (cost of delay) |
|----|------|------|:--------:|:------:|--------------------------|
| TD-01 | No version control (`.git` absent) | Governance | **Critical** | Hours | No rollback/audit trail; all CI workflows are dead letters |
| TD-02 | No table-creating migrations (34 tables unmanaged) | Data | **Critical** | 1–2 days | Environments cannot be provisioned or reproduced; drift undetectable |
| TD-03 | Weak default JWT secret, no production validator | Security | **High** | Hours | Silent auth bypass if env var unset |
| TD-04 | Prompt-injection guardrail is a 4-marker stub | Security | **High** | 1–2 weeks | Indirect injection via retrieved content unmitigated |
| TD-05 | Website and PDF corpora duplicate each other | Knowledge | **High** | Days | Measured retrieval regression; redundant vectors; ambiguous attribution |
| TD-06 | 5 failing tests + `ComponentHealth` import drift | Quality | **High** | Hours | Suite cannot gate releases; prompt version drift (1.0.0 vs 1.1.0) went undetected |
| TD-07 | Coverage 41.57% vs configured 70% gate | Quality | **High** | Weeks | Regressions ship unnoticed |
| TD-08 | Loader mints a version but registration targets the active one | Ingestion | **Medium** | Days | Additive loads need manual checkpoint retargeting |
| TD-09 | Observability stubbed (no `/metrics`, OTel optional) | Ops | **Medium** | Days | No production telemetry, no SLO measurement |
| TD-10 | `run_local.py` does not load its env file | Ops | **Medium** | Hours | Silent 100% abstention; misdiagnosed as a KB failure |
| TD-11 | Retrieval exceptions swallowed without detail (`nodes.py:97`) | Backend | **Medium** | Hours | Root-cause analysis required log spelunking |
| TD-12 | Health endpoint covers only config + DB | Backend | **Medium** | Hours | Provider/vector outages invisible to orchestrators |
| TD-13 | No pipeline-layer backoff for provider 429 | Ingestion | **Medium** | Days | Burst load degrades to abstention |
| TD-14 | `pytest` absent from the runtime venv | Quality | **Low** | Minutes | Tests unrunnable as shipped |
| TD-15 | 27 files in ai/knowledge import `app.infrastructure` directly | Architecture | **Low** | Weeks | Persistence coupling; ports would be purer |
| TD-16 | 13 exact-duplicate chunk groups (shared cohort project text) | Chunking | **Low** | Days | Redundant vectors; top-k slots consumed twice |
| TD-17 | 3 TypeScript errors (`jest-axe` types) | Frontend | **Low** | Minutes | Typecheck not clean; a11y assertions untyped |
| TD-18 | Frontend coverage: 7 files / 13 tests | Frontend | **Medium** | Weeks | UI regressions (e.g. RBAC nav) ship unnoticed |
