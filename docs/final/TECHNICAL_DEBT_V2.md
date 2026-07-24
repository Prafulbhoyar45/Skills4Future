# Technical Debt Register V2

**Date:** 2026-07-24 · Independent post-production engineering audit. Read-only: no code, schema, prompt, embedding, retrieval or frontend behaviour was modified. Every figure is execution output.

Ordered by priority. Every item carries evidence, impact, recommendation and effort.

| ID | Item | Sev | Evidence | Impact | Recommendation | Effort | Pri |
|----|------|:---:|----------|--------|----------------|:------:|:---:|
| D-01 | 9 vulnerable Python packages | **Critical** | `pip-audit`: pyjwt, starlette ×7, langgraph stack | CVEs in auth + HTTP + orchestration | patch to fixed versions, regression-test | 1–3 d | P0 |
| D-02 | Frontend 1 critical + 2 high vulns | **Critical** | `npm audit --omit=dev` | exploitable client dependencies | upgrade Next/sharp with UI regression | 2–4 d | P0 |
| D-03 | HNSW index never used | **High** | `idx_scan = 0`; EXPLAIN → Seq Scan | vector scalability unproven; all latency figures are seq-scan | benchmark ≥100k vectors | 2–3 d | P1 |
| D-04 | Circuit breaker documented, absent | **High** | no breaker in `registry.py`; 4.4 s abstentions under 30×429 | provider incident becomes latency incident | implement documented breaker | 2–3 d | P1 |
| D-05 | 337 lint violations | **High** | `ruff check app/` vs project config | CI gate fails; readability drift | 178 auto-fixable, then burn down | 3–5 d | P1 |
| D-06 | 117 mypy errors / 47 files | **High** | `mypy app` | type gate fails; latent contract bugs | incremental strictness | 1–2 wk | P1 |
| D-07 | No E2E tests | **High** | 132 unit / 0 E2E | UI+API regressions escape (2 already did) | ~6 Playwright journeys | 3–5 d | P1 |
| D-08 | No metrics exporter | **High** | no `/metrics`; in-process only | metrics lost on restart; no monitoring | Prometheus exporter | 3–5 d | P1 |
| D-09 | No alerts / SLOs | **High** | none in repo | incidents found by users | define SLOs + alert rules | 1 wk | P1 |
| D-10 | Indirect prompt injection unmitigated | **Medium** | RC3 screens query only | poisoned document could steer answers | screen retrieved content | 1–2 wk | P2 |
| D-11 | DB credential default ungated | **Medium** | `settings.py:86` | known credential if env unset | extend production validator | hours | P2 |
| D-12 | Shallow health checks | **Medium** | config+DB only | provider/vector outage invisible | add components | hours | P2 |
| D-13 | Exception swallowed without detail | **Medium** | `nodes.py:97` | slow root-cause analysis | log `exc_info` | hours | P2 |
| D-14 | 15 dead imports, 44 stale `noqa` | **Medium** | ruff F401 / RUF100 | debt signal; suppressions outlive causes | auto-fix | 1 d | P2 |
| D-15 | No DR plan or restore rehearsal | **Medium** | absent from 211 docs | RTO/RPO undefined | document + drill | 1 wk | P2 |
| D-16 | Frontend a11y thin | **Medium** | 4 `aria-*`, 7 `role=` | WCAG unproven | audit + remediate | 1–2 wk | P2 |
| D-17 | Only 2 ADRs | **Medium** | `find` over docs | rationale not captured | ADR per significant decision | ongoing | P3 |
| D-18 | Domain imports infrastructure directly | **Low** | 27 files | persistence coupling | repository port | 2 wk | P3 |
| D-19 | HS256 symmetric JWT | **Low** | settings | limits multi-service trust | RS256/OIDC seam | 1 wk | P3 |
| D-20 | `pool_pre_ping` config drift | **Low** | code default vs runtime env | reviewed config ≠ deployed config | reconcile | hours | P3 |
| D-21 | Heuristic reranker | **Info** | `HeuristicReranker` | caps precision | evaluate cross-encoder | 1 wk | P3 |

**Totals:** 2 Critical · 7 High · 8 Medium · 3 Low · 1 Informational.
