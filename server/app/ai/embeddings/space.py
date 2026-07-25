"""Embedding space — the platform's true compatibility contract.

The 2026-07-24 incident review established that the platform does not depend on Gemini; it
depends on a single **embedding space**. Vectors may only be compared with vectors produced
under identical geometry, and the vendor is merely one component of that geometry.

An embedding space is the full set of properties that must match before a cosine
comparison is meaningful:

    provider · model · dimension · distance metric · normalization · schema version

Two vectors are comparable **iff** their ``space_id`` values are equal. Everything that
changes the geometry is inside the hash, so equality is sufficient — there is no partial
or "close enough" compatibility.

Why this matters more than a provider check: a provider mismatch usually surfaces as an
error, but a *space* mismatch has **no symptom at all**. pgvector still returns an
ordering, the grounding gate still scores it, citations still resolve to real documents,
and the assistant answers confidently from chunks selected by a meaningless distance. It
is the one failure mode nothing downstream can detect, which is why it is refused up front
rather than handled later.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

# Bumped only when the *encoding contract* changes (e.g. a different normalization or task
# profile), not when a provider is added. Part of the space id, so a bump invalidates
# compatibility deliberately rather than silently.
EMBEDDING_SCHEMA_VERSION = "1"


class DistanceMetric(str, Enum):
    """Must match the pgvector operator class backing the ANN index.

    Live index: ``hnsw (vector vector_cosine_ops)`` → ``COSINE``.
    """

    COSINE = "cosine"
    L2 = "l2"
    INNER_PRODUCT = "ip"

    @property
    def pgvector_ops(self) -> str:
        return {
            DistanceMetric.COSINE: "vector_cosine_ops",
            DistanceMetric.L2: "vector_l2_ops",
            DistanceMetric.INNER_PRODUCT: "vector_ip_ops",
        }[self]

    @property
    def operator(self) -> str:
        return {
            DistanceMetric.COSINE: "<=>",
            DistanceMetric.L2: "<->",
            DistanceMetric.INNER_PRODUCT: "<#>",
        }[self]


# --------------------------------------------------------------------------------------
# Per-space physical storage (Embedding Space Contract v2).
#
# pgvector fixes a width per column and per ANN index, so one column can hold exactly one
# embedding space. Contract v1 (Gemini, 1536) and Contract v2 (bge-m3, 1024) must coexist,
# because rollback v4 -> v3 -> v4 is a governance requirement and a rollback that required
# re-embedding would not be a rollback.
#
# Each supported width therefore has its own column and its own HNSW index. Retrieval
# selects the column from the ACTIVE KB version's recorded dimension, so a version can only
# ever be searched in the space its vectors actually occupy.
VECTOR_COLUMNS: dict[int, str] = {
    1536: "vector",  # Contract v1 — gemini-embedding-001
    1024: "vector_1024",  # Contract v2 — bge-m3 (self-hosted)
}


def vector_column_for(dimension: int) -> str:
    """Physical column holding vectors of ``dimension``. Raises for unsupported widths.

    Refusing an unknown width is deliberate: silently choosing a column would store or
    query vectors in the wrong space, which is undetectable downstream.
    """
    try:
        return VECTOR_COLUMNS[dimension]
    except KeyError:
        raise ValueError(
            f"No vector storage for {dimension}-dimensional embeddings. Supported widths: "
            f"{sorted(VECTOR_COLUMNS)}. Adding one requires a column plus its own ANN index."
        ) from None


class Normalization(str, Enum):
    """Cosine similarity assumes unit-norm vectors; recorded so it cannot drift silently."""

    L2 = "l2"
    NONE = "none"


@dataclass(frozen=True)
class EmbeddingSpace:
    """An immutable description of one comparable vector geometry."""

    provider: str
    model: str
    dimension: int
    metric: DistanceMetric = DistanceMetric.COSINE
    normalization: Normalization = Normalization.L2
    schema_version: str = EMBEDDING_SCHEMA_VERSION

    @property
    def space_id(self) -> str:
        """Deterministic 16-char identity. Stable across processes, hosts and releases."""
        payload = ":".join(
            (
                self.provider,
                self.model,
                str(self.dimension),
                self.metric.value,
                self.normalization.value,
                self.schema_version,
            )
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    @property
    def model_version_label(self) -> str:
        """The legacy ``embeddings.embed_model_version`` label (``provider:model``).

        Retained so existing rows — written before spaces were first-class — remain
        readable and backfillable without touching a single vector.
        """
        return f"{self.provider}:{self.model}"

    def is_compatible_with(self, other: EmbeddingSpace | None) -> bool:
        """Exact identity. Deliberately not a similarity or subset test."""
        return other is not None and self.space_id == other.space_id

    def describe(self) -> str:
        return (
            f"{self.provider}:{self.model}@{self.dimension}/"
            f"{self.metric.value}/{self.normalization.value}#{self.schema_version} "
            f"[{self.space_id}]"
        )

    def as_dict(self) -> dict[str, str | int]:
        return {
            "provider": self.provider,
            "model": self.model,
            "dimension": self.dimension,
            "metric": self.metric.value,
            "normalization": self.normalization.value,
            "schema_version": self.schema_version,
            "space_id": self.space_id,
        }


def runtime_embedding_space() -> EmbeddingSpace:
    """The space the CURRENT PROCESS would produce query vectors in.

    Derived entirely from configuration, so it is knowable before any provider call — which
    is what allows startup to refuse a mismatch instead of discovering it in production.
    """
    from app.config import get_settings

    settings = get_settings()
    return EmbeddingSpace(
        provider=settings.ai.embedding_provider,
        model=settings.ai.embedding_model,
        dimension=settings.database.embedding_dimension,
        metric=DistanceMetric(settings.database.distance_metric),
        normalization=Normalization.L2,
    )


class IncompatibleEmbeddingSpaceError(RuntimeError):
    """Raised when a query would cross embedding spaces. Never downgraded to a warning."""

    def __init__(self, runtime: EmbeddingSpace, active: EmbeddingSpace | None) -> None:
        self.runtime = runtime
        self.active = active
        super().__init__(
            "Embedding space mismatch — refusing to serve. "
            f"runtime={runtime.describe()} active_kb="
            f"{active.describe() if active else '<unrecorded>'}. "
            "Comparing vectors across spaces returns plausible but wrong chunks and cannot "
            "be detected downstream."
        )


__all__ = [
    "EMBEDDING_SCHEMA_VERSION",
    "DistanceMetric",
    "EmbeddingSpace",
    "IncompatibleEmbeddingSpaceError",
    "Normalization",
    "runtime_embedding_space",
]
