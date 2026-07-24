"""Request-scoped logging context (LLD §10 / AICD §3).

Correlation and trace IDs are propagated end-to-end (client → server → AI → worker
→ logs → audit). We store them in :class:`contextvars.ContextVar` so they are
available to any logger without threading them through call signatures, and so they
are safe under async concurrency.

Phase 2.1 provides the primitives. The middleware that populates them from the
``X-Correlation-Id`` header is added in the Backend/API phase (AICD §3).
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar

# Absent until a request/worker sets them; formatters render "-" when unset.
correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)
trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)


def new_correlation_id() -> str:
    """Generate a new correlation id (UUID4 string) — EDD §17 UUID convention."""
    return str(uuid.uuid4())


def bind_context(
    correlation_id: str | None = None,
    trace_id: str | None = None,
) -> None:
    """Bind ids to the current context. A missing correlation id is generated.

    Called by request middleware / worker entrypoints in later phases. Provided
    now so foundation code and tests can exercise contextual logging.
    """
    correlation_id_var.set(correlation_id or new_correlation_id())
    if trace_id is not None:
        trace_id_var.set(trace_id)
