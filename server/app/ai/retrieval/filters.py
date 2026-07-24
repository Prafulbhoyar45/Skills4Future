"""Retrieval pre-filters (EDD §5, FR-2.9).

Builds the SQLAlchemy WHERE conditions applied BEFORE the ANN order-by so unauthorized,
expired, or wrong-language chunks NEVER enter similarity ranking. This is the
security-critical "metadata pre-filter before ANN" invariant expressed in code.

Filters:
* **Role** — ``role ∈ chunk_metadata.role_scopes`` (role-scoped retrieval).
* **Language** — exact language match when specified.
* **Lifecycle** — effective/expiry window (only currently-effective content).
* **Knowledge version** — restrict to a specific KB version when specified.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import ColumnElement, and_, func, or_

from app.ai.contracts import RetrievalFilter
from app.infrastructure.persistence.models import Chunk, ChunkMetadata


def build_conditions(flt: RetrievalFilter) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []

    # Role scope — role must be a member of the chunk's authorized roles (@>).
    conditions.append(ChunkMetadata.role_scopes.contains([flt.role]))

    # Language exact match (EDD §15). None → cross-language allowed (fallback handled upstream).
    if flt.language:
        conditions.append(ChunkMetadata.language == flt.language)

    # Lifecycle / effective window (EDD §6). Null bounds = unbounded.
    now = datetime.now(timezone.utc)
    conditions.append(
        or_(ChunkMetadata.effective_date.is_(None), ChunkMetadata.effective_date <= now)
    )
    conditions.append(
        or_(ChunkMetadata.expiry_date.is_(None), ChunkMetadata.expiry_date >= now)
    )

    # Knowledge version restriction (EDD §6) — cite the exact version in effect.
    if flt.kb_version_id is not None:
        conditions.append(Chunk.kb_version_id == flt.kb_version_id)

    return conditions


def combined(flt: RetrievalFilter) -> ColumnElement[bool]:
    return and_(*build_conditions(flt))


__all__ = ["build_conditions", "combined"]
