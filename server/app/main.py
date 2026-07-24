"""ASGI entrypoint (LLD §5, SIDA §13).

``app`` is the module-level ASGI application uvicorn serves:

    uvicorn app.main:app --host 0.0.0.0 --port 8000

Phase 2.3 wires the framework only — no feature routes. The container CMD in
``server/Dockerfile`` is updated to run this in this phase.
"""

from __future__ import annotations

from app.core import create_app

app = create_app()
