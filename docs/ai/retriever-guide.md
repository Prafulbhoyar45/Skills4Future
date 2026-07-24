# Retriever Guide (EDD §5, FR-2.9)

`app/ai/retrieval/`. Metadata-pre-filter-before-ANN.

- **VectorStore** (pgvector): applies the role/language/lifecycle/version WHERE filter, THEN
  orders by cosine distance (HNSW) and limits top-k — one atomic query. Unauthorized/expired/
  wrong-language chunks never enter ranking (security + performance invariant).
- **filters.py**: role via `role_scopes @> [role]`; language exact; effective/expiry window;
  KB version restriction.
- **VectorRetriever**: embed query → filtered ANN. **KeywordRetriever/HybridRetriever** are
  placeholders (EDD §5 hybrid, reserved).
- **IndexManager**: ANALYZE + `hnsw.ef_search` tuning hooks; blue/green reindex seam (EDD §5).
