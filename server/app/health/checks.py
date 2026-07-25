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
    except Exception as exc:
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
    except Exception as exc:
        return ComponentHealth("database", ComponentStatus.DOWN, str(exc))


async def check_readiness(
    *,
    include_database: bool = True,
    include_ai: bool = True,
    use_probes: bool = True,
) -> HealthReport:
    """Aggregate readiness across dependencies (AICD §4.9).

    ``include_ai`` adds the components that determine whether the assistant can actually
    answer a question: the embedding provider, the generation provider, the knowledge base
    and vector search. Before these existed, readiness reported UP throughout a total chat
    outage, because configuration and the database were both genuinely healthy — the
    endpoint was answering a narrower question than operators believed.

    Any DOWN component makes the service NOT READY, so a service that cannot embed a query
    can never report READY.
    """
    components = [check_configuration()]
    if include_database:
        components.append(await _check_database())
    if include_ai:
        components.extend(await _check_ai_dependencies(use_probes=use_probes))

    if any(c.status is ComponentStatus.DOWN for c in components):
        overall = ComponentStatus.DOWN
    elif any(c.status is ComponentStatus.DEGRADED for c in components):
        overall = ComponentStatus.DEGRADED
    else:
        overall = ComponentStatus.UP
    return HealthReport(status=overall, components=components)


async def _check_ai_dependencies(*, use_probes: bool) -> list[ComponentHealth]:
    """AI-plane dependencies. Imported lazily so health stays importable without the AI stack."""
    try:
        from app.health.providers import (
            check_embedding_provider,
            check_generation_provider,
            check_knowledge_base,
            check_vector_search,
        )
    except Exception as exc:  # pragma: no cover - import guard
        return [ComponentHealth("ai_dependencies", ComponentStatus.DOWN, str(exc)[:160])]

    out = [
        check_embedding_provider(use_probe=use_probes),
        check_generation_provider(use_probe=use_probes),
    ]
    for check in (check_knowledge_base, check_vector_search):
        try:
            out.append(await check())
        except Exception as exc:
            out.append(ComponentHealth(check.__name__, ComponentStatus.DOWN, str(exc)[:160]))
    return out
