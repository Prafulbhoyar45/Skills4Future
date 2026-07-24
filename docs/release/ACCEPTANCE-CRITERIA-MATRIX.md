# Acceptance Criteria Matrix (SRS §17 → verification)

| AC | Criterion | Verified by | Status |
|----|-----------|-------------|--------|
| AC-1 | Grounded answer + correct citation + KB version | golden grounded cases + citation scorers | Framework ✅ (execution gated on OI-1/8) |
| AC-2 | No-KB question → abstain, no fabrication | golden abstain/negative cases; hallucination_rate=0 | ✅ |
| AC-3 | Answer in input language + override | multilingual golden case (g-004) | Framework ✅ [TBC OI-1] |
| AC-4 | Multi-turn follow-ups use context | ChatUseCase conversation persistence | Backend ✅ |
| AC-5 | Role-scoped: no cross-role leakage | golden g-005/g-006 (trainer vs student) | ✅ |
| AC-6 | Admin ingest/approve/version without code | knowledge APIs + workflow engine | Backend ✅ |
| AC-7 | Every interaction audit-logged w/ sources+versions | AuditLog interaction record | ✅ |
| AC-8 | Input/output guardrails resist injection | golden injection cases (g-008/g-009); guardrails present | ✅ |
| AC-9 | Analytics dashboards per role; PII-free stakeholder | admin read-only endpoints | Backend ✅ |
| AC-10 | Escalation creates support record | Escalation entity + FR-4 | Backend ✅ |
| AC-11 | Eval suite gates CI on thresholds | release-gate.yml + release_gate.py | ✅ (thresholds [TBC OI-3]) |
| AC-12 | NFR targets (avail/latency/security/a11y) | perf budgets + security scans + a11y tests | Harness ✅ (staging measure) |
| AC-13 | DSR export/delete + retention behavior | soft/hard delete + retention metadata | Backend ✅ [TBC OI-10] |
