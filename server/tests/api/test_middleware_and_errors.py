"""Middleware + exception-handler tests (Phase 2.3, AICD §3/§12)."""

from __future__ import annotations

import pytest


@pytest.mark.unit
def test_correlation_id_generated_and_echoed(client) -> None:  # type: ignore[no-untyped-def]
    resp = client.get("/api/v1/health/live")
    assert "X-Correlation-Id" in resp.headers
    assert "X-Request-Id" in resp.headers


@pytest.mark.unit
def test_correlation_id_honored_from_client(client) -> None:  # type: ignore[no-untyped-def]
    corr = "client-supplied-corr-id"
    resp = client.get("/api/v1/health/live", headers={"X-Correlation-Id": corr})
    assert resp.headers["X-Correlation-Id"] == corr


@pytest.mark.unit
def test_security_headers_present(client) -> None:  # type: ignore[no-untyped-def]
    resp = client.get("/api/v1/health/live")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"


@pytest.mark.unit
def test_unknown_route_returns_canonical_error_envelope(client) -> None:  # type: ignore[no-untyped-def]
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    # AICD §12 canonical envelope shape.
    assert set(body.keys()) >= {"code", "message", "category", "correlation_id", "retryable"}
    assert body["code"] == "http.404"
