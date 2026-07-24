"""API v1 routers (AICD §4). Registered with the framework router registry (Phase 2.3).

``register_api_v1`` is idempotent so repeated ``create_app`` calls (tests) don't double-register
routers (which would collide OpenAPI operation ids).
"""

from app.api.router import register_feature_router
from app.api.v1.routers import admin, auth, chat, conversations, knowledge

_registered = False


def register_api_v1() -> None:
    global _registered
    if _registered:
        return
    for module in (auth.router, chat.router, conversations.router, knowledge.router, admin.router):
        register_feature_router(module)
    _registered = True


__all__ = ["register_api_v1"]
