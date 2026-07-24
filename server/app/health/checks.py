"""Health checks aggregator (AICD §4.9).

Readiness aggregates dependency health (configuration + database). Liveness is a
trivial process check (handled in the route). Structured results feed the readiness
endpoint and, later, synthetic monitoring (SIDA §10).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ComponentStatus(str, Enum):
    UP = "up"
    DOWN = "down"
    DEGRADED = "degraded"


@dataclass
class ComponentHealth:
    name: str
    status: ComponentStatus
    detail: str | None = None


@dataclass
class HealthReport:
    status: ComponentStatus
    components: list[ComponentHealth] = field(default_factory=list)

    @property
    def is_ready(self) -> bool:
        return self.status is ComponentStatus.UP


def check_configuration() -> ComponentHealth:
    """Confirm settings load & validate (fail-fast contract — LLD §9.1)."""
    try:
        from app.config import get_settings

        settings = get_settings()
        _ = settings.environment  # touch a field to ensure it materialized
        return ComponentHealth("configuration", ComponentStatus.UP)
    except Exception as exc:  # noqa: BLE001 - health must not raise
        return ComponentHealth("configuration", ComponentStatus.DOWN, str(exc))


async def _check_database() -> ComponentHealth:
    try:
        from app.infrastructure.persistence.health import check_database_health

        health = await check_database_health()
        if health.connected and health.pgvector_available:
            return ComponentHealth("database", ComponentStatus.UP)
        if health.connected:
            return ComponentHealth("database", ComponentStatus.DEGRADED, "pgvector missing")
        return ComponentHealth("database", ComponentStatus.DOWN, health.detail)
    except Exception as exc:  # noqa: BLE001
        return ComponentHealth("database", ComponentStatus.DOWN, str(exc))


async def check_readiness(*, include_database: bool = True) -> HealthReport:
    """Aggregate readiness across dependencies (AICD §4.9)."""
    components = [check_configuration()]
    if include_database:
        components.append(await _check_database())

    if any(c.status is ComponentStatus.DOWN for c in components):
        overall = ComponentStatus.DOWN
    elif any(c.status is ComponentStatus.DEGRADED for c in components):
        overall = ComponentStatus.DEGRADED
    else:
        overall = ComponentStatus.UP
    return HealthReport(status=overall, components=components)
