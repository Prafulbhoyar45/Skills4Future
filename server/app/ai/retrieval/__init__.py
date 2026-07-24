"""Retrieval framework + vector store foundation (EDD §5, FR-2.9)."""

from app.ai.retrieval.index_manager import IndexManager
from app.ai.retrieval.retriever import (
    HybridRetriever,
    KeywordRetriever,
    Retriever,
    VectorRetriever,
)
from app.ai.retrieval.similarity import SimilarityMetric, distance_to_score
from app.ai.retrieval.vector_store import VectorStore

__all__ = [
    "VectorStore",
    "IndexManager",
    "SimilarityMetric",
    "distance_to_score",
    "Retriever",
    "VectorRetriever",
    "KeywordRetriever",
    "HybridRetriever",
]
