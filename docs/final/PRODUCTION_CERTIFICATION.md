# Production Certification — RC1

**Audit date:** 2026-07-23 · **Board:** external enterprise architecture review · **Method:** read-only inspection + live execution. Every figure is execution output. No code, prompt, schema, API or configuration was modified during this audit.

## Certification decision: ❌ **NOT READY** (certification WITHHELD)

| Gate | Required | Actual | Result |
|------|----------|--------|:------:|
| Source control + rollback capability | version-controlled repo | **no `.git`** | ❌ FAIL |
| Reproducible schema | migrations create schema | **0 of 34 tables** | ❌ FAIL |
| Test suite green | all pass | 3 failed, 2 errors (server); 2 failed (client) | ❌ FAIL |
| Coverage gate | ≥ 70% (project's own) | **41.57%** | ❌ FAIL |
| Secret hygiene | no weak prod defaults | weak JWT default, **no guard** | ❌ FAIL |
| Prompt-injection defence | production classifier | **placeholder stub** | ❌ FAIL |
| Retrieval quality | no regression | **accuracy@1 −10.6 pts** | ❌ FAIL |
| Citation integrity | 0 hallucinated | **87/87 valid** | ✅ PASS |
| Grounded-or-abstain | enforced | verified, incl. under provider outage | ✅ PASS |
| Multilingual | 5 languages | verified, answers in query script | ✅ PASS |
| Vector store | indexed ANN, 0 orphans | HNSW, 46 ms, 0 orphans | ✅ PASS |
| Architecture integrity | layering enforced | 0 upward deps, framework-free AI layer | ✅ PASS |
| Deployment artifacts | containerised | Dockerfiles + compose (4 services) | ✅ PASS |
| Documentation | present | 193 documents | ✅ PASS |

**7 gates failed, 7 passed.** Two failures are absolute deployment blockers (C-1, C-2).

## What IS certified
The **runtime behaviour** of the assistant is certified as functionally sound: grounded answers with
verified citations, correct abstention, multilingual support, and a production-grade vector layer.

## What is NOT certified
Release governance, schema provisioning, security hardening, test integrity and retrieval
regression control. Until C-1 and C-2 are cleared this platform **must not be deployed to
production**, because it can neither be reliably rebuilt nor rolled back.
