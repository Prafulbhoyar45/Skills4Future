"""Shared pytest fixtures (LLD testing foundation).

Phase 2.1 provides only the fixtures the foundation needs. Fixtures for database,
AI, and API tests are added in their owning phases. Convention: fixtures are small,
composable, and never hit real external services (mock strategy — AICD §16).
"""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest

from app.config.settings import Environment, Settings
from app.logging import bind_context, configure_logging


@pytest.fixture(autouse=True)
def _configure_test_logging() -> Iterator[None]:
    """Ensure structured logging is configured for every test."""
    configure_logging(level="DEBUG", json_output=True)
    yield
    logging.getLogger().handlers.clear()


@pytest.fixture
def test_settings() -> Settings:
    """A deterministic settings object for unit tests (no env dependency)."""
    return Settings(environment=Environment.DEVELOPMENT)


@pytest.fixture
def request_context() -> Iterator[str]:
    """Bind a correlation id for the duration of a test and return it."""
    correlation_id = "test-correlation-id"
    bind_context(correlation_id=correlation_id, trace_id="test-trace-id")
    yield correlation_id
