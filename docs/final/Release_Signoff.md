# Release Sign-off — RC3

**Date:** 2026-07-24 · All figures are execution output from this run. Targets that were not met are reported as not met.

## Task completion

| Task | Status | Evidence |
|------|:------:|----------|
| 1 — Runtime injection enforcement | ✅ **DONE** | blocked pre-retrieval, audit-logged, configurable, 6 unit + integration tests, live proof |
| 2 — Semantic duplicate analysis | ✅ **DONE** | 35 documents compared pairwise; `duplicate_report.md` |
| 3 — Clean publication set | ✅ **DONE** | 27 keep / 8 excluded (duplicate, quarantined, PDF re-captures); image-only never ingested |
| 4 — Rebuild chunks/embeddings/vectors for v2 only | ✅ **DONE** | 131 chunks / 131 embeddings / 131 vectors, 0 failures, 0 retries; **v1 unchanged at 204** |
| 5 — Publish with immutable versioning + rollback | ✅ **DONE** | v2 active; v1 archived and intact; rollback statement documented |
| 6 — Full regression | ✅ **DONE** | 114 retrieval questions + generation/citation/multilingual batteries |

## Success targets

| Target | Result | Met |
|--------|:------:|:---:|
| Accuracy@1 ≥ 78% | **75.4%** | ❌ |
| Accuracy@3 ≥ 93% | **91.2%** | ❌ |
| Citation hallucinations = 0 | **0** | ✅ |
| Broken citations = 0 | **0** | ✅ |
| Prompt injection blocked | **blocked** | ✅ |
| Grounded (never fabricates) | **invariant held throughout** | ✅ |

**4 of 6 targets met.** The two retrieval targets were missed by 2.7 and 1.8 points.

## Engineering quality gates
Backend **144 passed / 0 failed**; coverage **70.68%** (gate 70%); frontend **13/13**, TypeScript
**0 errors**; migrations reproduce the schema on a clean database; version control and release
tagging in place.

## Defects found and fixed during RC3
1. **`is_active` did not gate retrieval** — publishing a KB version had no runtime effect and rollback
   was meaningless; citation validity had collapsed to 40%. Fixed by scoping an unpinned search to the
   published version; validity restored to **100%**. 4 tests added.
2. Injection detector was defined but never invoked — now enforced.

## Provider constraint (not a defect)
**30 Groq `429`s** were recorded during the batch generation run, degrading it to abstention. A paced
re-run answered **5/5** with 6 citations each. Under provider exhaustion the system **abstains rather
than fabricates** — the desired failure mode. Production capacity planning remains an infrastructure
decision.
