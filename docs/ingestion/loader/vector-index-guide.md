# Vector Index Guide (Phase 3.2 §7, §9)

The **HNSW index** on `embeddings.vector` is created by DDL (EDD §5, `vector_cosine_ops`) — the
loader does not create indexes. After bulk inserts, `VerificationLoader.finalize_index()` calls the
**existing** `IndexManager.analyze_embeddings()` to refresh planner stats.

`VerificationLoader.verify(kb_version)` checks integrity:
- every chunk has an embedding (no **orphan chunks**);
- embedding count == chunk count;
- **dimension consistency** (vector length == configured dimension);
- orphan vectors are prevented by FK `chunk_id ON DELETE CASCADE`.

Retrieval reuses the existing `VectorStore` (metadata-pre-filter-before-ANN) — unchanged.
