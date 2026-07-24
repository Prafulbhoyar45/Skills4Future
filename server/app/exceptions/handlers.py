"""Global exception handlers (LLD §11, AICD §12).

Maps every failure to the canonical :class:`ErrorEnvelope` with a consistent HTTP
status, logs it on the correct channel, and NEVER leaks internals/stack traces to the
client (AICD §12). Registered on the app by the application factory.

Category → HTTP status mapping (AICD §12):
    validation → 400 | authentication → 401 | authorization → 403 | business → 409
    provider → 502 | ai/database → 503 | rate_limit → 429 | internal → 500
Note: ``retrieval`` "no grounded answer" is a 200 abstention (a domain outcome), so it
is never raised as an error here — by design (grounded-or-abstain invariant).
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.exceptions.error_response import ErrorDetail, ErrorEnvelope
from app.exceptions.errors import (
    AppError,
    DatabaseError,
    ErrorCategory,
    InternalError,
    ValidationError,
)
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)
_sec = get_logger(LogChannel.SECURITY)

_STATUS_BY_CATEGORY: dict[ErrorCategory, int] = {
    ErrorCategory.VALIDATION: 400,
    ErrorCategory.AUTHENTICATION: 401,
    ErrorCategory.AUTHORIZATION: 403,
    ErrorCategory.BUSINESS: 409,
    ErrorCategory.PROVIDER: 502,
    ErrorCategory.AI: 503,
    ErrorCategory.DATABASE: 503,
    ErrorCategory.RATE_LIMIT: 429,
    ErrorCategory.RETRIEVAL: 503,  # only reached on genuine retrieval failure, not abstention
    ErrorCategory.INTERNAL: 500,
}


def _json(envelope: ErrorEnvelope, status_code: int) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=envelope.model_dump(mode="json"))


async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    status = _STATUS_BY_CATEGORY.get(exc.category, 500)
    envelope = ErrorEnvelope.from_exception(exc)
    channel_log = (
        _sec
        if exc.category in {ErrorCategory.AUTHENTICATION, ErrorCategory.AUTHORIZATION}
        else _log
    )
    channel_log.warning(
        "error.handled",
        extra={
            "event": "error.handled",
            "code": exc.code,
            "category": exc.category.value,
            "status": status,
        },
    )
    return _json(envelope, status)


async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        ErrorDetail(
            field=".".join(str(p) for p in err.get("loc", [])),
            code=str(err.get("type", "invalid")),
            message=str(err.get("msg", "invalid")),
        )
        for err in exc.errors()
    ]
    envelope = ErrorEnvelope.from_exception(
        ValidationError("Request validation failed.", code="validation.invalid_input"),
        details=details,
    )
    return _json(envelope, 422)


async def _database_handler(_: Request, exc: SQLAlchemyError) -> JSONResponse:
    _log.error("error.database", extra={"event": "error.database", "type": type(exc).__name__})
    envelope = ErrorEnvelope.from_exception(DatabaseError())
    return _json(envelope, 503)


async def _http_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    # Map framework HTTP errors (e.g. 404) into the canonical envelope.
    category = ErrorCategory.VALIDATION if exc.status_code < 500 else ErrorCategory.INTERNAL
    envelope = ErrorEnvelope(
        code=f"http.{exc.status_code}",
        message=str(exc.detail),
        category=category,
        correlation_id=_corr(),
        trace_id=_trace(),
        retryable=exc.status_code >= 500,
    )
    return _json(envelope, exc.status_code)


async def _unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
    # Never leak internals. Log full detail server-side only.
    _log.error("error.unhandled", extra={"event": "error.unhandled", "type": type(exc).__name__})
    envelope = ErrorEnvelope.from_exception(InternalError())
    return _json(envelope, 500)


def _corr() -> str:
    from app.logging.context import correlation_id_var

    return correlation_id_var.get() or "-"


def _trace() -> str:
    from app.logging.context import trace_id_var

    return trace_id_var.get() or "-"


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all handlers to the application (called by the factory)."""
    app.add_exception_handler(AppError, _app_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_handler)  # type: ignore[arg-type]
    app.add_exception_handler(SQLAlchemyError, _database_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, _http_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _unhandled_handler)
