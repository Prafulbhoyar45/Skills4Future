"""Application factory tests (Phase 2.3)."""

from __future__ import annotations

import pytest
from fastapi import FastAPI

from app.core import create_app


@pytest.mark.unit
def test_create_app_returns_fastapi() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title.startswith("Skills4Future")


@pytest.mark.unit
def test_openapi_is_3_1_with_tags_and_security_schemes() -> None:
    app = create_app()
    schema = app.openapi()
    assert schema["openapi"] == "3.1.0"  # AICD §15
    tag_names = {t["name"] for t in schema.get("tags", [])}
    assert {"health", "meta"} <= tag_names
    # Security-scheme placeholders declared but not enforced (AICD §6/§15).
    schemes = schema["components"]["securitySchemes"]
    assert "bearerAuth" in schemes
    assert "apiKey" in schemes


@pytest.mark.unit
def test_versioned_routes_registered() -> None:
    app = create_app()
    paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/health" in paths
    assert "/api/v1/version" in paths
