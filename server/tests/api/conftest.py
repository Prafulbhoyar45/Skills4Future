"""API test fixtures (Phase 2.3).

Builds the application via the factory and exposes a synchronous ``TestClient`` (httpx
transport). These tests exercise the FRAMEWORK (factory, middleware, health, errors) —
no business logic, no live database (health DB checks are patched where needed).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
