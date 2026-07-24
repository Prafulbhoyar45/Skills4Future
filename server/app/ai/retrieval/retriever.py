"""Retriever framework (LLD §6, FR-2.9).

* ``Retriever`` — the port used by the graph's Retrieval node.
* ``VectorRetriever`` — embeds the query and runs filtered ANN via the vector store.
* ``KeywordRetriever`` / ``HybridRetriever`` — PLACEHOLDERS (lexical + fusion) reserved
  for a later enhancement (EDD §5 hybrid search).

Role/language/lifecycle/version filtering is enforced by the vector store's pre-filter
(``filters.py``). No orchestration here — the graph orchestrates.
"""

from __future__ import annotations

from typing import Protocol

from app.ai.contracts import RetrievalFilter, RetrievedChunk
from app.ai.embeddings.service import EmbeddingService
from app.ai.retrieval.vector_store import VectorStore


class Retriever(Protocol):
    async def retrieve(
        self, query: str, flt: RetrievalFilter, *, top_k: int
    ) -> list[RetrievedChunk]: ...


class VectorRetriever:
    """Semantic retriever: embed query → filtered ANN (metadata pre-filter before ANN)."""

    def __init__(self, embedding_service: EmbeddingService, vector_store: VectorStore) -> None:
        self._embeddings = embedding_service
        self._store = vector_store

    async def retrieve(
        self, query: str, flt: RetrievalFilter, *, top_k: int
    ) -> list[RetrievedChunk]:
        [query_vector] = await self._embeddings.embed_texts([query])
        return await self._store.similarity_search(query_vector, flt, top_k=top_k)


class KeywordRetriever:
    """PLACEHOLDER — lexical/full-text retriever (EDD §5 hybrid). Reserved."""

    async def retrieve(
        self, query: str, flt: RetrievalFilter, *, top_k: int
    ) -> list[RetrievedChunk]:
        raise NotImplementedError("Keyword retrieval is a later enhancement (EDD §5 hybrid)")


class HybridRetriever:
    """PLACEHOLDER — vector + lexical fusion (RRF). Reserved (EDD §5)."""

    async def retrieve(
        self, query: str, flt: RetrievalFilter, *, top_k: int
    ) -> list[RetrievedChunk]:
        raise NotImplementedError("Hybrid retrieval is a later enhancement (EDD §5)")
