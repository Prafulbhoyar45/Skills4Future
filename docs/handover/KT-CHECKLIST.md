# Knowledge Transfer Checklist

- [ ] Walk the frozen architecture set (SRS→ARB) + the eight phase exit reports.
- [ ] Run `make setup`, `make dev`, `scripts/arch_check.py`, `scripts/final_validation.py`.
- [ ] Trace a chat request end-to-end: client → API (thin) → ChatUseCase → AIOrchestrator (graph,
      grounding gate, retrieval pre-filter, citations, confidence) → persistence + audit.
- [ ] Review the release-gate workflow + how the eval gate blocks a non-performing system.
- [ ] Review the Governance Decision Log + open blockers (minors/privacy, DPAs, OI-3/8/1/6).
- [ ] Review runbooks (incident/recovery/operations) + rollback drill.
- [ ] Confirm access: repos, CI secrets (OIDC), vault, cloud, dashboards.
- [ ] Own the RACI (OPERATIONAL-RESPONSIBILITIES).
- [ ] Sign the handover acceptance.
