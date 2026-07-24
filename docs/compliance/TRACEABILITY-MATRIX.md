# Traceability Matrix — RC1

Business goal → SRS requirement → design (HLD/LLD/EDD/AICD) → implementation phase → verification.

| Goal | SRS | Design | Implemented (phase) | Verified |
|------|-----|--------|---------------------|----------|
| Accurate grounded answers | FR-2.1/2.3, NFR-4/5 | HLD §1, LLD §6, AIEO | AI runtime (2.5), API (2.6) | arch-check, golden grounded, scorers |
| No hallucination | NFR-5 | LLD §6 guardrails | 2.5 | hallucination_rate scorer; guardrails test |
| Cite sources | FR-2.5/2.6 | EDD §3 Citation | 2.4/2.5/2.6 | citation scorers; compliance matrix |
| Abstain when no answer | FR-2.4 | LLD §6 grounding gate | 2.5 | golden abstain; two-sided abstention |
| Multilingual | FR-1.3 | HLD §4, AIEO §15 | 2.5/2.7 | multilingual golden [TBC OI-1] |
| Role-scoped access | FR-2.9 | EDD §8, LLD §13 | 2.2/2.5/2.6 | role_scope golden g-005/g-006 |
| Content maintainable | FR-5 | EDD §6 | 2.4 | knowledge workflow tests |
| Auditability | FR-8 | EDD §10 | 2.2/2.6 | audit report; nine-channel test |
| Scale at peak | NFR-3/R8 | HLD §12, SIDA §11 | 2.3 | perf harness (staging) |
| Thin transport | — | AICD | 2.6 | arch-check thin-API |
| Frontend zero-AI | — | HLD §4 | 2.7 | arch-check frontend |
| Quality gates before release | AC-11 | AIEO §14 | 2.8 | release-gate machinery (executed) |

**Every FR/AC traces to an implementation phase and a verification.** Items whose *values* are TBC
(languages, thresholds, embedding model) trace to a mechanism that is present and gated.
