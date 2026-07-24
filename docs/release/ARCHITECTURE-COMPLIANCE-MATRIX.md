# Architecture Compliance Matrix (Phase 2.8)

Maps each **critical invariant** to how it is implemented and how it is **verified**. All rows
verified by an automated check where marked ✅ (arch-check / eval / tests).

| Invariant | Implementation | Verification | Status |
|-----------|----------------|--------------|--------|
| Grounded-or-abstain | `ai/guardrails/grounding.py` (GroundingGate) short-circuits before generation; 3 nodes route to abstention | `arch_check` invariant check + golden abstain cases | ✅ |
| No hallucination by design | HallucinationGuard + ResponseValidator gate answers | `test_scorers` hallucination_rate; golden negatives | ✅ |
| Every answer citeable | CitationGenerator; `Citation` persisted; ChatUseCase writes citations | golden `expected_citation_doc_ids`; citation scorers | ✅ |
| Every answer reconstructable | AuditLog interaction snapshot (question/outcome/sources/kb+prompt version) | EDD §10 model + ChatUseCase audit write | ✅ |
| Provider abstraction | `LLMProvider`/`EmbeddingProvider` ports; adapters; router+fallback | `arch_check` import-resolution; provider tests | ✅ |
| Immutable prompt versions | `PromptVersion` (unique name+version); recorded per answer | EDD unique constraint; audit `prompt_version_ref` | ✅ |
| Immutable knowledge versions | `KnowledgeBaseVersion` monotonic; never mutated (except publish flag) | EDD §6; VersionManager | ✅ |
| Metadata pre-filter before ANN | Retriever filters role/lang/date THEN ANN; `ChunkMetadata` composite/GIN indexes | EDD §5; `retrieval/filters.py` | ✅ |
| Role-scoped retrieval | `RetrievalFilter.role` applied pre-ANN; RLS reserved | FR-2.9; golden role_scope cases (g-005/g-006) | ✅ |
| Thin API | Routers delegate to use-cases/orchestrator only | `arch_check` thin-api check | ✅ |
| Frontend contains zero AI | No AI/vector/prompt code client-side | `arch_check` frontend check | ✅ |
