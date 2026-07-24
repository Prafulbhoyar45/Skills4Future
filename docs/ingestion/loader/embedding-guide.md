# Embedding Guide (Phase 3.2 §4-6)

`ChunkLoader` chunks each APPROVED document's Markdown with the **existing** `FixedSizeChunkStrategy`
(no new algorithm), persisting `Chunk` + `ChunkMetadata` (document id, ordinal, role scope, language,
KB version). Idempotent: a (document, KB version) that already has chunks is skipped.

`EmbeddingLoader` embeds chunks **without an embedding** (LEFT JOIN ... IS NULL) using the
**existing** `EmbeddingService` (batching, retry, dimension validation inherited). Vectors are stored
via the existing persistence layer (`Embedding` rows). It **never regenerates** an existing vector;
supports checkpoint/resume + metrics (chunks/sec, vectors/sec, skipped, failures, retries).

Provider abstraction preserved: the embedding model is the configured provider (`S4F_AI_*`) — the
loader never implements a model.
