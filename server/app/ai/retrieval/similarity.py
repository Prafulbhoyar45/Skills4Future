"""Similarity abstraction (EDD §5). Distance metric + distance→score normalization."""

from __future__ import annotations

from enum import Enum


class SimilarityMetric(str, Enum):
    COSINE = "cosine"          # matches the HNSW vector_cosine_ops index (EDD §5)
    L2 = "l2"
    INNER_PRODUCT = "inner_product"


def distance_to_score(distance: float, metric: SimilarityMetric = SimilarityMetric.COSINE) -> float:
    """Convert a pgvector distance into a [0,1] relevance score (higher = more relevant).

    Cosine distance is in [0,2]; score = 1 - distance/2 keeps it bounded and monotonic.
    """
    if metric is SimilarityMetric.COSINE:
        return max(0.0, min(1.0, 1.0 - distance / 2.0))
    # L2 / inner-product normalization is metric-specific; cosine is the configured default.
    return max(0.0, min(1.0, 1.0 / (1.0 + distance)))
