# Audit Report — RC1 (EDD §10, FR-8)

- **Coverage:** every chat interaction writes an immutable `AuditLog` (question, outcome, source
  chunk ids, KB version, prompt version, role, correlation id). Admin actions + workflow transitions
  are audited. Auth/security decisions logged on the security channel.
- **Integrity:** append-only + hash-chain columns (`prev_hash`/`record_hash`) → tamper-evident.
- **Reconstructability:** the version tuple (kb/prompt/model/embed) + retrieval log make every answer
  reconstructable (grounded-or-abstain invariant).
- **Verification:** `AuditRepository` is append+read only (EDD §10); nine log channels intact
  (verification test).

**Status:** ✅ audit design implemented and verified. Retention/export policy periods **[TBC OI-10]**.
