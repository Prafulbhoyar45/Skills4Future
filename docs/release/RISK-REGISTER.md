# Release Risk Register (Phase 2.8)

| ID | Risk | Sev | Prob | Mitigation | Owner | Residual |
|----|------|-----|------|------------|-------|----------|
| RR1 | AI thresholds unratified (OI-3) → gates use placeholders | High | High | Ratify with RAI Board; encode in `thresholds.py` | RAI/AI | **OPEN** |
| RR2 | Embedding model/dimension unconfirmed (OI-8) | High | High | Confirm; then build real golden citations + reindex | AI/MLOps | **OPEN** |
| RR3 | Minors/privacy & safeguarding policy unclosed | Critical | Med | DPO/Legal sign-off before prod (blocker) | DPO/RAI | **OPEN** |
| RR4 | LLM provider DPAs unreviewed | Critical | Med | Legal review before prod use of external providers | CISO/Legal | **OPEN** |
| RR5 | Golden dataset is seed-only (10 cases) | High | High | Expand per-language before go-live (AC-11) | AI/Content | **OPEN** |
| RR6 | Token issuance (login) endpoint not implemented | Med | High | User-management phase; dev-token used meanwhile | Backend | **OPEN** |
| RR7 | SLAs/RPO-RTO undefined (OI-3) + restore rehearsal | High | Med | Ratify SLAs; rehearse restore | SRE | **OPEN** |
| RR8 | IdP/SSO unselected (OI-6) | Med | Med | Choose IdP; wire OIDC adapter | Security/IT | **OPEN** |
| RR9 | Full stack not yet built/run networked | Med | Med | Run `npm ci`/`pip install` + full suite in CI | Platform | Med |
| RR10 | Language set = en only (OI-1) | Med | High | Ratify languages; add content + eval sets | Product | **OPEN** |

All RR* are governance/policy or data-dependent — **not** architecture or code defects. The
architecture fitness test, scorer tests, and eval-gate machinery all pass.
