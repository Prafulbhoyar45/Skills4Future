# AI Readiness Sign-off — RC1 (AIEO)

| Decision | Status | Required action | Owner |
|----------|--------|-----------------|-------|
| Embedding model + dimension | **PENDING (OI-8)** | Confirm model; set `S4F_DB_EMBEDDING_DIMENSION`; blue/green reindex | AI/MLOps |
| Prompt versions frozen | ✅ mechanism | Freeze the shipped `PromptVersion`(s) at Go; immutable + recorded per answer | AI |
| Knowledge version frozen | ✅ mechanism | Publish + freeze the go-live `KnowledgeBaseVersion` | Content |
| Golden dataset approved | **PENDING (OI-1/OI-8)** | Expand per language; RAI Board approval | AI/Content |
| Evaluation thresholds approved | **PENDING (OI-3)** | Ratify; encode in `thresholds.py`; gate blocks on them | RAI/AI |
| Provider routing approved | ✅ config | Confirm primary + fallback chain; DPAs reviewed | AI/CISO |
| Abstention thresholds approved | **PENDING (OI-3)** | Ratify two-sided abstention targets | RAI/AI |

**Invariants confirmed in code (arch-check):** grounded-or-abstain gates present, citations required,
immutable prompt/KB versions, metadata pre-filter before ANN, role-scoped retrieval, provider abstraction.

**Recommendation:** CONDITIONAL SIGN-OFF — the AI runtime and gate machinery are verified; the
listed **data/threshold decisions must be ratified by the Responsible-AI Board** before Full GO.
