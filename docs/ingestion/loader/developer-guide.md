# Loader Developer Guide (Phase 3.2)

## Design
Thin orchestration over frozen services — **zero duplicate implementations**:
`RegistrationLoader -> DocumentRegistrationService`, `ApprovalLoader -> ApprovalService`,
`ChunkLoader -> FixedSizeChunkStrategy`, `EmbeddingLoader -> EmbeddingService`,
`VerificationLoader -> IndexManager`, `PublicationLoader -> KnowledgeRepository`.

## Files
`manifest_reader` (validate) · `incremental` (change detection) · `checkpoint` (resume) ·
`registration/approval/chunking/embedding/verification/publication` (stage loaders) ·
`orchestrator` (wires stages, per-stage session/commit) · `metrics`.

## Invariants (arch-check enforced)
- No modification to Knowledge Platform / Embedding Service / Retriever / API / Frontend.
- Grounded-or-abstain, immutable versions, provider abstraction, metadata-first + role-scoped
  retrieval, thin API, frontend zero-AI — all preserved (the loader only prepares/publishes knowledge).
- No import cycles; every `app.*` import resolves.

## Test
Offline: manifest/incremental/checkpoint (run without a DB). DB-guarded: full register->…->publish
against a test Postgres with a dimension-matched `MockEmbeddingProvider` (`S4F_RUN_DB_TESTS=true`).
