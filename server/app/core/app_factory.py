"""FastAPI application factory (LLD §5, AICD §1/§15).

``create_app()`` is the composition root. It assembles — in the correct order — the
lifespan, middleware stack, exception handlers, OpenAPI metadata, and the versioned API
router. It registers NO feature routes and constructs NO business services (Phase 2.3).

Middleware order (outermost first) is deliberate:
    TrustedHost → CORS → SecurityHeaders → BodySizeLimit → RequestLogging → CorrelationId
so that correlation ids are bound closest to the endpoint (innermost) and security/host
checks run first at the edge (SIDA §6).
"""

from __future__ import annotations

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import Receive, Scope, Send

from app.api import build_api_router
from app.api.dto.common import LivenessResponse
from app.config import Settings, get_settings
from app.exceptions.handlers import register_exception_handlers
from app.middleware import (
    BodySizeLimitMiddleware,
    CorrelationIdMiddleware,
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
)

# OpenAPI tag metadata (AICD §15). One tag per domain.
OPENAPI_TAGS = [
    {"name": "health", "description": "Liveness/readiness probes (AICD §4.9)."},
    {"name": "meta", "description": "Service version and metadata."},
    {
        "name": "chat",
        "description": "Grounded-or-abstain chat + streaming + feedback (AICD §4.3, §5).",
    },
    {
        "name": "knowledge",
        "description": "Knowledge registration, versions, approval (AICD §4.4/§4.5).",
    },
    {"name": "admin", "description": "Administration status/metadata (AICD §4.6–§4.10)."},
]


def _openapi_servers(settings: Settings) -> list[dict[str, str]]:
    return [{"url": settings.server.root_path or "/", "description": settings.environment.value}]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and return the configured FastAPI application."""
    settings = settings or get_settings()

    app = FastAPI(
        title="Skills4Future AI Chat Agent API",
        version=settings.app_version,
        summary="Grounded-or-abstain, citation-required RAG assistant API.",
        openapi_version="3.1.0",  # AICD §15
        openapi_tags=OPENAPI_TAGS,
        servers=_openapi_servers(settings),
        root_path=settings.server.root_path,
        lifespan=_lifespan(),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    _configure_middleware(app, settings)
    register_exception_handlers(app)

    # Root liveness alias for orchestrator probes (distinct operation_id).
    @app.get(
        "/health/live", tags=["health"], operation_id="getRootLiveness", include_in_schema=False
    )
    async def _root_liveness() -> LivenessResponse:
        return LivenessResponse(status="alive")

    # Register the Phase 2.6 API v1 feature routers (idempotent), then mount the versioned API.
    from app.api.v1.routers import register_api_v1

    register_api_v1()
    app.include_router(build_api_router())

    # Security-scheme placeholders are declared in OpenAPI post-processing (AICD §15) —
    # wired when authentication lands (later phase). See _security_schemes note below.
    _declare_security_scheme_placeholders(app)

    return app


def _lifespan():  # type: ignore[no-untyped-def]
    from app.core.lifespan import lifespan

    return lifespan


# Platform liveness/readiness probes (Render, Kubernetes, load balancers) arrive with a Host
# header that differs from the public host, so TrustedHostMiddleware would reject them with
# HTTP 400 "Invalid host header" before the route runs. These endpoints are public and expose
# no authenticated data, so they are exempt from host validation. Every other route keeps full
# TrustedHost protection.
_HEALTH_PROBE_PATHS = frozenset(
    {"/health/live", "/health/ready", "/api/v1/health/live", "/api/v1/health/ready"}
)


class HealthProbeTrustedHostMiddleware(TrustedHostMiddleware):
    """TrustedHostMiddleware that skips Host validation for platform health probes only."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope.get("path", "").rstrip("/") in _HEALTH_PROBE_PATHS:
            await self.app(scope, receive, send)  # bypass host check for probes
            return
        await super().__call__(scope, receive, send)


def _configure_middleware(app: FastAPI, settings: Settings) -> None:
    from app.api.v1.middleware import RateLimitMiddleware

    sec = settings.security
    # NOTE: Starlette applies middleware in REVERSE registration order, so the LAST added
    # runs OUTERMOST. We add innermost-first to achieve the documented order.
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        RateLimitMiddleware,
        enabled=sec.rate_limit_enabled,
        per_minute=sec.rate_limit_per_minute,
        burst=sec.rate_limit_burst,
    )
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.server.max_request_body_bytes)
    app.add_middleware(SecurityHeadersMiddleware, enable_hsts=sec.enable_hsts)
    app.add_middleware(GZipMiddleware, minimum_size=settings.server.gzip_min_size_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sec.cors_allow_origins,
        allow_credentials=sec.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Correlation-Id", "X-Request-Id"],
    )
    app.add_middleware(HealthProbeTrustedHostMiddleware, allowed_hosts=sec.trusted_hosts)


def _declare_security_scheme_placeholders(app: FastAPI) -> None:
    """Reserve OpenAPI security schemes (AICD §6/§15) WITHOUT enforcing auth.

    Documents Bearer JWT + API key so the contract is visible to consumers/SDK gen; no
    dependency actually enforces them in Phase 2.3 (no authentication implemented).
    """
    # Applied lazily via a custom openapi() so it survives schema regeneration.
    base_openapi = app.openapi

    def custom_openapi() -> dict:
        schema = base_openapi()
        components = schema.setdefault("components", {})
        components.setdefault(
            "securitySchemes",
            {
                "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
                "apiKey": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
            },
        )
        return schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
