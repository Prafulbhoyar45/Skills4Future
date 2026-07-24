"""API layer (LLD §5). Routers, DTOs, and DI wiring. No feature routes in Phase 2.3."""

from app.api.router import API_V1_PREFIX, build_api_router, register_feature_router

__all__ = ["API_V1_PREFIX", "build_api_router", "register_feature_router"]
