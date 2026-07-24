# Security Sign-off — RC1 (SIDA §6 / AICD §13)

| Control | Status | Evidence |
|---------|--------|----------|
| Dependency audit (pip-audit/npm audit) | ✅ wired | `security.yml`, `release-gate.yml` |
| Secret scanning (gitleaks) | ✅ pass | pre-commit + CI; no committed secrets (verified) |
| SBOM | ✅ generated | `release/RC1/SBOM.spdx.json` (37 pkgs) |
| OWASP Top-10 / LLM Top-10 | ✅ design + tests | SIDA §6; injection golden cases |
| Prompt injection (direct + indirect) | ✅ | golden g-008/g-009; `guardrails/injection.py` |
| Jailbreak / refusal policy | ✅ | r-001; policy engine |
| RBAC | ✅ | permission guards; role-scope cases g-005/g-006 |
| JWT auth | ✅ | sign/validate roundtrip test; 401 envelope |
| API keys | ✅ | hashed lookup validator |
| Security headers | ✅ | middleware + test |
| Rate limiting | ✅ | token-bucket middleware (config-gated) |
| Encryption (transit/at-rest) | ✅ design | TLS + KMS (infra phase) |

**Residual risks (pre-prod, governance not code):** external pen-test, provider DPAs (BLOCKER),
IdP/SSO selection. **Recommendation:** CONDITIONAL SIGN-OFF — code-level controls verified;
close DPAs + pen-test before external-provider production use.
