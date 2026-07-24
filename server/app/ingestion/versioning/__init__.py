"""Ingestion versioning (Phase 3.1).

Tags every document with the connector version + framework version so re-ingestion and future
re-indexing are traceable. Knowledge-base versioning (immutable KB versions) remains a
Knowledge-Platform concern (EDD §6) — ingestion only records the connector/framework version.
"""

from __future__ import annotations

from app.ingestion import CONNECTOR_FRAMEWORK_VERSION

__all__ = ["CONNECTOR_FRAMEWORK_VERSION", "provenance"]


def provenance(connector_id: str, connector_version: str) -> dict:
    return {
        "framework_version": CONNECTOR_FRAMEWORK_VERSION,
        "connector_id": connector_id,
        "connector_version": connector_version,
    }
