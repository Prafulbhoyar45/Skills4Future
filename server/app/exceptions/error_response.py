"""Canonical error envelope (AICD §12).

A single, consistent error shape used everywhere. Later phases return this from the
exception-handling middleware; defining it now guarantees every team maps to the
same contract. Field names are frozen (AICD §12) — do not rename.

This is a foundation *DTO shape* only — no HTTP wiring here (that is the API phase).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.exceptions.errors import AppError, ErrorCategory
from app.logging.context import correlation_id_var, trace_id_var


class ErrorDetail(BaseModel):
    """A single field-level error (AICD §11 validation DTO)."""

    field: str
    code: str
    message: str


class ErrorEnvelope(BaseModel):
    """Standard error response body (AICD §12).

    Note: ``timestamp`` is intentionally NOT stamped here. Per the platform's
    determinism rules, wall-clock stamping is done at the emitting boundary
    (middleware) in a later phase; the foundation keeps this model pure.
    """

    code: str = Field(..., description="Stable machine-readable slug")
    message: str = Field(..., description="Human-readable, safe message")
    category: ErrorCategory
    correlation_id: str
    trace_id: str
    retryable: bool = False
    details: list[ErrorDetail] = Field(default_factory=list)

    @classmethod
    def from_exception(
        cls,
        error: AppError,
        *,
        details: list[ErrorDetail] | None = None,
    ) -> "ErrorEnvelope":
        """Build the envelope from a domain error + current request context.

        Correlation/trace ids are pulled from context vars (LLD §10) so the client
        can link the failure to server logs/audit (AICD §12).
        """
        return cls(
            code=error.code,
            message=error.message,
            category=error.category,
            correlation_id=correlation_id_var.get() or "-",
            trace_id=trace_id_var.get() or "-",
            retryable=error.retryable,
            details=details or [],
        )
