"""API versioning + router registry (AICD §1.4, §13).

Assembles the versioned API router (``/api/v1``). Feature phases register their routers
via :func:`register_feature_router` — the registry is the extension point so new modules
plug in without editing the factory. Phase 2.3 registers ONLY framework routers
(health, meta); there are no feature routers yet.

Future major versions (``/api/v2``) attach the same way with a new registry — a
deprecation placeholder is documented in the backend guide (AICD §17).
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import health, meta

API_V1_PREFIX = "/api/v1"

# Registry of feature routers appended by later phases. Empty by design in Phase 2.3.
_feature_routers: list[APIRouter] = []


def register_feature_router(router: APIRouter) -> None:
    """Register a feature router to be mounted under ``/api/v1`` (later phases)."""
    _feature_routers.append(router)


def build_api_router() -> APIRouter:
    """Build the versioned API router with framework + any registered feature routers."""
    api = APIRouter(prefix=API_V1_PREFIX)
    # Framework routers (always present).
    api.include_router(health.router)
    api.include_router(meta.router)
    # Feature routers (none in Phase 2.3).
    for r in _feature_routers:
        api.include_router(r)
    return api
