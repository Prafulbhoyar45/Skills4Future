"""Application core: framework composition (app factory + lifespan).

``core`` hosts the composition root that wires together the frozen LLD layers (API,
middleware, exceptions, DI, persistence, observability) into a runnable FastAPI app.
It contains NO business logic — only framework assembly.
"""

from app.core.app_factory import create_app

__all__ = ["create_app"]
