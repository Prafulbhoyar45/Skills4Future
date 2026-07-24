# RC3 Enterprise Certification Review

**Date:** 2026-07-24 · All figures are execution output from this run. Targets that were not met are reported as not met.

# DECISION: ✅ **PRODUCTION READY**

Enterprise Certification is **withheld** — not because of a defect, but because two explicitly
stated numeric success targets were not met. Both RC2 conditions are fully closed, and a further
latent architectural defect was found and fixed during this release.

## RC2 conditions — both CLOSED

| RC2 condition | Status | Evidence |
|---------------|:------:|----------|
| Injection detectors not invoked at runtime | ✅ **CLOSED** | enforced pre-retrieval; live: `refused / unsafe / 0 citations`; audit-logged; configurable; 6 tests |
| Duplicates in the live index; retrieval regression | ✅ **CLOSED** | KB v2 published (27 docs / 131 chunks); accuracy@1 **67.5% → 75.4%**, accuracy@3 **86.8% → 91.2%** |

## Why not 🏆 ENTERPRISE CERTIFIED

| Target | Required | Measured | Gap |
|--------|:--------:|:--------:|:---:|
| Accuracy@1 | ≥ 78% | **75.4%** | −2.7 pts |
| Accuracy@3 | ≥ 93% | **91.2%** | −1.8 pts |

Evidence shows all 10 residual misses are questions where the retrieved document **is** a legitimate
official source, penalised by a single-expected-document metric (see
`RETRIEVAL_COMPARISON_RC2_vs_RC3.md`). That is a plausible mitigation — but the board's targets are
numeric, the numbers were not reached, and **no document was deleted and no test reclassified to
close the gap**. Certification therefore waits for either a genuine retrieval improvement or a
board-approved revision of the measurement method.

## Why PRODUCTION READY is justified

| Dimension | Evidence |
|-----------|----------|
| Security | injection blocked at runtime + audit trail; production JWT fail-fast; no hardcoded secrets |
| Grounding | grounded-or-abstain held in every run, including under 30 provider `429`s |
| Citations | **65/65 valid**, 0 hallucinated, 0 broken — DB-verified |
| Knowledge integrity | v2 de-duplicated; quarantined document excluded; image-only excluded without OCR; **unique PDF knowledge retained** (SDP answers at 0.826) |
| Versioning | immutable; v1 intact at 204 chunks; rollback documented and available |
| Reproducibility | schema builds from migrations on a clean database |
| Quality gates | 144 backend tests, 70.68% coverage, 13/13 frontend, 0 TS errors |
| Multilingual | EN/HI/GU/Roman-HI/Roman-GU answered **in the query's own script**, 6 citations each |

## Conditions to reach Enterprise Certification
1. Close the retrieval gap — extend the canonical corpus so single-source questions resolve
   unambiguously (e.g. homepage/contact coverage), **or** obtain board approval for a topic-level
   scoring method that credits any correct official source.
2. Extend injection enforcement to retrieved content (indirect injection) under separate authorisation.
3. Provision provider capacity so batch traffic is not degraded to abstention by `429`s.

## Board statement
The platform is safe to operate: it enforces security at runtime, never fabricates, cites verifiably,
supports rollback, and reproduces its own schema. It is **approved for production deployment** and
**not yet certified at enterprise grade**, pending the measured retrieval targets.
