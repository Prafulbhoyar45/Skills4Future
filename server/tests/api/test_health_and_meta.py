"""Health & version endpoint tests (Phase 2.3, AICD §4.9/§4.10)."""

from __future__ import annotations

import pytest

from app.health import ComponentHealth, ComponentStatus, HealthReport


@pytest.mark.unit
def test_liveness(client) -> None:  # type: ignore[no-untyped-def]
    resp = client.get("/api/v1/health/live")
    assert resp.status_code == 200
    assert resp.json()["status"] == "alive"


@pytest.mark.unit
def test_root_liveness_alias(client) -> None:  # type: ignore[no-untyped-def]
    assert client.get("/health/live").status_code == 200


@pytest.mark.unit
def test_health_includes_configuration_component(client) -> None:  # type: ignore[no-untyped-def]
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    names = {c["name"] for c in resp.json()["components"]}
    assert "configuration" in names


@pytest.mark.unit
def test_readiness_returns_503_when_down(client, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # Signature must mirror production: check_readiness(include_database=True).
    async def _down(*_args, **_kwargs) -> HealthReport:  # type: ignore[no-untyped-def]
        return HealthReport(
            status=ComponentStatus.DOWN,
            components=[ComponentHealth("database", ComponentStatus.DOWN, "unreachable")],
        )

    monkeypatch.setattr("app.api.routes.health.check_readiness", _down)
    resp = client.get("/api/v1/health/ready")
    assert resp.status_code == 503
    assert resp.json()["status"] == "down"


@pytest.mark.unit
def test_version(client) -> None:  # type: ignore[no-untyped-def]
    resp = client.get("/api/v1/version")
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "skills4future-chat-agent"
    assert body["api_version"] == "v1"
