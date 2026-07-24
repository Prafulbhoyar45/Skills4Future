# Governance Decision Log (Phase 2.9 §4)

Records the disposition of every outstanding Open Issue (OI) at RC1. **No decision is fabricated** —
items requiring an owner's ratification are recorded as **PENDING** with the required action. The
Program Governance Board owns closure before production Go.

| OI | Item | Status | Recommended decision | Owner | Blocking prod? |
|----|------|--------|----------------------|-------|----------------|
| OI-1 | Supported language set + parity | **PENDING** | Ratify set; expand golden per language | Product/Program | Yes (multilingual claims) |
| OI-3 | AI thresholds + SLAs/RPO-RTO | **PENDING** | Ratify numbers; encode in `thresholds.py` | RAI/AI/SRE | Yes (release gate) |
| OI-6 | IdP/SSO selection | **PENDING** | Choose IdP; wire OIDC adapter | Security/IT | No (dev-token/JWT works); Yes for enterprise SSO |
| OI-8 | Embedding model + dimension | **PENDING** | Confirm model; set dim; build real citations | AI/MLOps | Yes (retrieval quality) |
| — | Minors / privacy / safeguarding | **PENDING (BLOCKER)** | DPO/Legal policy + DSR + consent | DPO/RAI/Legal | **Yes — hard blocker** |
| — | Data retention periods | **PENDING** | Ratify per store; automate purge | Data Governance/Legal | Yes (compliance) |
| — | LLM provider DPAs | **PENDING (BLOCKER)** | Legal review per provider | CISO/Legal | **Yes — for external providers** |
| — | Data residency / region | **PENDING** | Choose region per residency | Cloud/Legal | Yes (infra provisioning) |
| — | Golden dataset expansion | **PENDING** | Expand from content-gaps; RAI approve | AI/Content | Yes (AC-11 gate) |

## Risk acceptance
No risk may be accepted that weakens a **critical invariant** (grounded-or-abstain, citeable,
role-scoped, immutable versions). Non-invariant residual risks may be time-boxed accepted by the
Program Governance Board with a documented owner + review date. Two items are **hard blockers**
(minors/privacy, provider DPAs) and are NOT eligible for risk-acceptance bypass.

## Decision
RC1 is **engineering-complete and compliant with the frozen architecture**. Production Go is
**conditional** on closing the PENDING items above (see Go/No-Go).
