"""Reading the embedding space of what is actually stored.

Separated from ``space.py`` so the value object stays pure and dependency-free. Everything
here answers one question: *what geometry do the vectors in this database actually have?* —
read from the database rather than inferred from configuration, because configuration is
exactly what may be wrong.

Three independent sources of truth are exposed, and startup checks all three:

* the KB version's **recorded** space (ADR-015 columns),
* the space **derived** from its embedding rows (authoritative fallback for versions
  written before the columns existed),
* the **physical** column dimension and index operator class.

A disagreement between any of them is a defect, not a preference.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import text

from app.ai.embeddings.space import (
    EMBEDDING_SCHEMA_VERSION,
    DistanceMetric,
    EmbeddingSpace,
    Normalization,
)

# Maps the pgvector operator class a physical index was built with back to a metric.
_OPS_TO_METRIC = {
    "vector_cosine_ops": DistanceMetric.COSINE,
    "vector_l2_ops": DistanceMetric.L2,
    "vector_ip_ops": DistanceMetric.INNER_PRODUCT,
}

VECTOR_INDEX_NAME = "ix_embeddings_vector_hnsw"


@dataclass(frozen=True)
class ActiveKnowledgeBase:
    """The active KB version and the embedding space its vectors occupy."""

    version_id: uuid.UUID
    version_number: int
    space: EmbeddingSpace | None
    space_source: str  # "recorded" | "derived" | "unknown"
    chunk_count: int
    embedding_count: int


async def load_active_kb(conn) -> ActiveKnowledgeBase | None:  # type: ignore[no-untyped-def]
    """Load the active KB version with its embedding space.

    Prefers the recorded ADR-015 columns; falls back to deriving the space from the version's
    own embedding rows so versions predating the columns are still governed rather than
    exempt.
    """
    row = (
        await conn.execute(
            text(
                """
                SELECT v.id, v.version_number,
                       v.embedding_provider, v.embedding_model, v.embedding_dimension,
                       v.distance_metric, v.normalization, v.embedding_schema_version,
                       v.embedding_space_id,
                       (SELECT count(*) FROM chunks c WHERE c.kb_version_id = v.id),
                       (SELECT count(*) FROM embeddings e
                          JOIN chunks c2 ON c2.id = e.chunk_id
                         WHERE c2.kb_version_id = v.id)
                FROM kb_versions v
                WHERE v.is_active
                ORDER BY v.version_number DESC
                LIMIT 1
                """
            )
        )
    ).first()
    if row is None:
        return None

    (
        version_id,
        version_number,
        provider,
        model,
        dimension,
        metric,
        normalization,
        schema_version,
        _space_id,
        chunks,
        embeddings,
    ) = row

    space: EmbeddingSpace | None
    if provider and model and dimension and metric:
        space = EmbeddingSpace(
            provider=provider,
            model=model,
            dimension=int(dimension),
            metric=DistanceMetric(metric),
            normalization=Normalization(normalization or "l2"),
            schema_version=schema_version or EMBEDDING_SCHEMA_VERSION,
        )
        source = "recorded"
    else:
        space = await derive_space_from_embeddings(conn, version_id)
        source = "derived" if space else "unknown"

    return ActiveKnowledgeBase(
        version_id=version_id,
        version_number=int(version_number),
        space=space,
        space_source=source,
        chunk_count=int(chunks),
        embedding_count=int(embeddings),
    )


async def derive_space_from_embeddings(  # type: ignore[no-untyped-def]
    conn, version_id: uuid.UUID
) -> EmbeddingSpace | None:
    """Derive the space from the vectors themselves.

    Returns ``None`` when the version holds no vectors, or when it holds **more than one**
    model — a mixed version must never be summarised into a single space, because doing so
    would licence exactly the cross-space comparison this module exists to prevent.
    """
    # ADR-016: a row occupies exactly one per-space column, so coalesce their widths.
    rows = (
        await conn.execute(
            text(
                "SELECT DISTINCT e.embed_model_version, "
                "  COALESCE(vector_dims(e.vector), vector_dims(e.vector_1024)) "
                "FROM embeddings e JOIN chunks c ON c.id = e.chunk_id "
                "WHERE c.kb_version_id = :vid"
            ),
            {"vid": version_id},
        )
    ).all()
    if len(rows) != 1:
        return None

    label, dimension = str(rows[0][0]), int(rows[0][1])
    provider, _, model = label.partition(":")
    if not provider or not model:
        return None
    metric = await index_metric(conn) or DistanceMetric.COSINE
    return EmbeddingSpace(
        provider=provider,
        model=model,
        dimension=dimension,
        metric=metric,
        normalization=Normalization.L2,
    )


async def index_metric(conn, dimension: int | None = None) -> DistanceMetric | None:  # type: ignore[no-untyped-def]
    """The distance metric the ANN index for this embedding space was PHYSICALLY built with.

    Read from ``pg_indexes`` rather than trusted from configuration: a configured metric
    that disagrees with the index means every search silently uses the wrong geometry.
    ADR-016 gives each space its own index, so the width selects which one to inspect.
    """
    from app.ai.embeddings.space import vector_column_for

    name = VECTOR_INDEX_NAME
    if dimension is not None:
        column = vector_column_for(dimension)
        name = VECTOR_INDEX_NAME if column == "vector" else f"ix_embeddings_{column}_hnsw"
    row = (
        await conn.execute(
            text("SELECT indexdef FROM pg_indexes WHERE indexname = :name"),
            {"name": name},
        )
    ).first()
    if row is None:
        return None
    indexdef = str(row[0])
    for ops, metric in _OPS_TO_METRIC.items():
        if ops in indexdef:
            return metric
    return None


async def column_dimension(conn, dimension: int | None = None) -> int | None:  # type: ignore[no-untyped-def]
    """Declared width of the per-space column that stores ``dimension``-wide vectors.

    ADR-016: each embedding space has its own column, so "the" vector column no longer
    exists. Startup asks for the column matching the RUNTIME width and confirms the
    database really declares it that wide — catching a schema that disagrees with the
    configured contract. Defaults to the Contract v1 column when no width is supplied.
    """
    from app.ai.embeddings.space import vector_column_for

    column = vector_column_for(dimension) if dimension is not None else "vector"
    row = (
        await conn.execute(
            text(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid = 'embeddings'::regclass AND attname = :col"
            ),
            {"col": column},
        )
    ).first()
    if row is None:
        return None
    declared = str(row[0])  # "vector(1536)"
    start, end = declared.find("("), declared.find(")")
    if start == -1 or end == -1:
        return None
    try:
        return int(declared[start + 1 : end])
    except ValueError:
        return None


__all__ = [
    "VECTOR_INDEX_NAME",
    "ActiveKnowledgeBase",
    "column_dimension",
    "derive_space_from_embeddings",
    "index_metric",
    "load_active_kb",
]
