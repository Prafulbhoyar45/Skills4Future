# Architecture (Frozen v1.0)

These eight documents are the **only source of truth** for the project. They were
reviewed and approved by the Enterprise Architecture Review Board (ARB) and the
architecture is **FROZEN**.

| # | Document | Answers |
|---|----------|---------|
| 1 | SRS — Software Requirements Specification | *What* the system must do |
| 2 | HLD — High-Level Design | *How* it is structured |
| 3 | LLD — Low-Level Design | *How* modules are built |
| 4 | EDD — Enterprise Database Design | *How* data persists |
| 5 | AICD — API & Interface Contract Design | *How* components talk |
| 6 | SIDA — Security, Infrastructure & DevOps | *How* it runs securely |
| 7 | AIEO — AI Evaluation, Safety & MLOps | *How* the AI stays correct & safe |
| 8 | ARB — Final Architecture Sign-off | Approval, freeze & conditions |

> **Placement:** the approved document files are stored here (PDF/Markdown) by the
> program. This README is the canonical index. Implementation code references them
> by section (e.g. `LLD §10`, `AICD §12`).

## Freeze & change control (ARB §18)

- **Baseline:** the eight documents at **v1.0**.
- **Allowed without ARB re-review:** closing `[TBC]` values into existing config
  structures; non-breaking additive API fields; new adapters at defined extension
  points; bug fixes preserving contracts and the grounded-or-abstain invariant.
- **Requires ARB re-review (ACR):** altering the grounded-or-abstain invariant;
  changing tier boundaries or the four-role model; replacing a core technology;
  modifying a frozen ADR; weakening a security/safety gate.

## Core invariant (upheld at every layer)

**Grounded-or-abstain, citation-required, no hallucination, multilingual,
provider-independent.**

## Open Issues Register (ARB §11)

The consolidated `[TBC]` dependencies (languages, minors/privacy, SLAs/thresholds,
data residency, source-precedence, IdP/SSO, escalation role, embedding model,
provider DPAs, retention, license) are tracked by the Program Governance Board.
Implementation phases must respect their blocking impact.
