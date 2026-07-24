# Maintenance Log — Skills4Future AI Assistant

**Mode:** maintenance (post-production). Architecture frozen. No features, no redesign, no API/prompt/LangGraph/retrieval/embedding changes.
**Rule:** every change must be justified by production evidence, user feedback, monitoring, or a security advisory — and must ship with a maintenance record.

---

## Cycle M-01 — 2026-07-24

**Trigger:** documented open conditions carried from `RC5_CERTIFICATION.md` (CI gates not green) plus defects surfaced by static analysis during that work. No work was invented; every item traces to a prior recorded finding.

### Changes

| ID | Change | Category | Justification (evidence) | Risk |
|----|--------|----------|--------------------------|:----:|
| **M-01.1** | Fixed `NameError` in `scripts/diag_rag_generation.py` — the variable was assigned as `H` but referenced as `headers` | **Bug fix** | `ruff F821 Undefined name 'headers'`. The RAG generation diagnostic **would crash on execution** — introduced by an incomplete rename during RC5 lint cleanup | Low |
| **M-01.2** | Removed dead `titles` binding (and the then-unused `Document` import) in the same script | Bug fix / dead code | `ruff F841/F401` | Low |
| **M-01.3** | Shutdown now **logs** a failed DB-engine disposal instead of `except: pass` | **Observability** | `ruff S110`. A failed pool disposal (leaked connections) was previously invisible in production. Shutdown behaviour unchanged — only the silence removed | Low |
| **M-01.4** | Removed unused `datetime.timezone` import from `app/ingestion/pipeline` | Dead code | `ruff F401` | None |
| **M-01.5** | Merged a nested `if` in the website extractor's boilerplate filter | Code quality | `ruff SIM102`; behaviour-identical | Low |
| **M-01.6** | `scripts/kb_build_v2.py` rollback hint converted from `%`-format to f-string | Code quality | `ruff UP031` | None |
| **M-01.7** | Renamed unused loop variable `lang` → `_lang` in the QA harness | Code quality | `ruff B007` | None |
| **M-01.8** | Wrapped 8 over-length lines (comments, docstrings, HTML test fixtures) | CI | `ruff E501` | None |
| **M-01.9** | Narrow, per-line justified suppressions: `S310` (crawler URL fetch — the connector's purpose; URLs are canonicalised and domain-restricted upstream), `S608` (a **printed** rollback hint, never executed as SQL), `N818` (`PublicationBlocked` is a raised public name; renaming would break callers), `›`/`»` added to `allowed-confusables` (breadcrumb separators inside a regex) | CI | each verified individually as a false positive | None |

### Verification

| Gate | Before | **After** |
|------|:------:|:---------:|
| `ruff check` | 21 findings | ✅ **All checks passed** |
| `ruff format --check` | green | ✅ **279 files already formatted** |
| `mypy app` (strict) | 117 errors | 117 errors (**unchanged — see below**) |
| `pytest` | 149 passed | ✅ **149 passed**, 9 skipped |
| Coverage (gate 70%) | 70.56% | ✅ **70.55%** |
| Ingestion suite (extractor refactor) | — | ✅ **23 passed** |
| Runtime smoke | — | ✅ health 200 · login 200 · injection guard `refused/unsafe`, 0 citations |

**Result: the `ruff` CI gate is now GREEN**, closing one of the two conditions recorded in RC5.

### Deliberately not done
* **mypy (117 errors) not attempted this cycle.** It is a multi-day strict-typing effort across 47 files. Attempting it inside a cycle that also touched runtime code would have made regression attribution impossible. Scheduled as its own cycle (**M-02**).
* **No prompt, API, LangGraph, retrieval or embedding code was touched.** The only `app/` runtime edits were the shutdown log (M-01.3) and the behaviour-identical extractor refactor (M-01.5), both regression-verified.
* **No suppression was added without individually verifying the finding was a false positive.**

---

## Standing maintenance backlog (evidence-linked, not yet scheduled)

| ID | Item | Category | Evidence | Est. | Priority |
|----|------|----------|----------|:----:|:--------:|
| M-02 | `mypy --strict` → 0 (117 errors, 47 of 223 files) | Typing | `RC5_CERTIFICATION.md` open condition | 2–4 d | P1 |
| M-03 | Metrics exporter (`/metrics`) + dashboards + alert rules/SLOs | Observability | `OBSERVABILITY_REVIEW.md` O-1/O-2/O-3 | 1–2 wk | P1 |
| M-04 | `langgraph-checkpoint` 3 CVEs (major bump, runtime-reachable) | Security | `DEPENDENCY_UPGRADE_REPORT.md` residual | 2–3 d | P1 |
| M-05 | HNSW benchmark at ≥100k vectors (crossover unmeasured) | Performance | `VECTOR_SEARCH_VALIDATION.md` | 2–3 d | P1 |
| M-06 | Provider circuit breaker (measured ~4.4 s/request under outage) | Reliability | `RESILIENCE_REPORT.md` | 2–3 d | P1 |
| M-07 | vitest 4 migration → clears 2 dev-only advisories | Security (dev) | `DEPENDENCY_MODERNIZATION.md` | 1–2 d | P2 |
| M-08 | Indirect prompt injection (screen retrieved content) | Security | `SECURITY_REVIEW.md` S-3 | 1–2 wk | P2 |
| M-09 | Disaster-recovery plan + restore rehearsal (RTO/RPO undefined) | Reliability | `RELIABILITY_REVIEW.md` R-2 | 1 wk | P2 |
| M-10 | Frontend accessibility depth (4 `aria-*`, 7 `role=`) | Quality | `ENTERPRISE_EXCELLENCE_AUDIT.md` M-7 | 1–2 wk | P2 |
| M-11 | Extend production secret validator to the DB credential | Security | `SECURITY_REVIEW.md` S-4 | hours | P2 |

**Nothing in this backlog is started without a scheduled cycle and its own maintenance record.**

---

## Operating rules for this platform

1. **No change without evidence.** A finding ID, advisory, monitoring signal, or user report is required — refactors "because it reads better" are rejected.
2. **One category per cycle where possible**, so a regression can be attributed unambiguously.
3. **Full gate run after every cycle:** `ruff check` · `ruff format --check` · `mypy` · `pytest` + coverage · frontend `tsc`/`eslint`/unit · Playwright E2E · runtime smoke.
4. **Suppressions require a per-line justification** naming why the finding is a false positive. Blanket rule-disabling or threshold-lowering to obtain a green gate is prohibited.
5. **Frozen surfaces:** public APIs, DB schema, prompts, LangGraph flow, retrieval, embeddings. A security defect is the only justification for touching them, and it must be recorded as such.
6. **Rollback stays available:** KB versions are immutable and archived versions are retained.
