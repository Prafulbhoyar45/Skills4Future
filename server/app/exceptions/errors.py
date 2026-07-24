"""Domain exception hierarchy (LLD §11).

Every failure category from the frozen design is represented by a typed exception
carrying a stable machine ``code``, a human-safe ``message``, its ``category``, and
a ``retryable`` flag. Later phases map these to the canonical error envelope and
HTTP status codes (AICD §12) via a single exception-handling middleware.

Design notes:
* Internal details / stack traces never cross the API boundary — the envelope
  exposes only ``code`` + safe ``message`` (AICD §12).
* ``ErrorCategory`` mirrors AICD §12 exactly; do not rename (frozen contract).
* Retrieval "no grounded answer" is a domain *outcome*, not an exception — it is
  intentionally absent here (handled as a 200 abstention in the AI phase).
"""

from __future__ import annotations

from enum import Enum


class ErrorCategory(str, Enum):
    """Canonical error categories (AICD §12)."""

    VALIDATION = "validation"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    BUSINESS = "business"
    AI = "ai"
    PROVIDER = "provider"
    DATABASE = "database"
    RETRIEVAL = "retrieval"
    RATE_LIMIT = "rate_limit"
    INTERNAL = "internal"


class AppError(Exception):
    """Base application error.

    Attributes
    ----------
    code:      Stable, machine-readable slug (e.g. ``"validation.invalid_input"``).
    message:   Human-readable, safe-to-return message (no internals).
    category:  One of :class:`ErrorCategory`.
    retryable: Whether the caller may safely retry (AICD §12).
    """

    category: ErrorCategory = ErrorCategory.INTERNAL
    default_code: str = "internal.error"
    default_message: str = "An unexpected error occurred."
    retryable: bool = False

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        retryable: bool | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.code = code or self.default_code
        if retryable is not None:
            self.retryable = retryable
        super().__init__(self.message)


class ValidationError(AppError):
    category = ErrorCategory.VALIDATION
    default_code = "validation.invalid_input"
    default_message = "The request failed validation."
    retryable = False


class AuthenticationError(AppError):
    category = ErrorCategory.AUTHENTICATION
    default_code = "auth.unauthenticated"
    default_message = "Authentication is required or has failed."
    retryable = False


class AuthorizationError(AppError):
    category = ErrorCategory.AUTHORIZATION
    default_code = "auth.forbidden"
    default_message = "You are not authorized to perform this action."
    retryable = False


class BusinessError(AppError):
    category = ErrorCategory.BUSINESS
    default_code = "business.rule_violation"
    default_message = "The operation violates a business rule."
    retryable = False


class AIError(AppError):
    category = ErrorCategory.AI
    default_code = "ai.orchestration_failed"
    default_message = "The AI orchestration failed."
    retryable = True


class ProviderError(AppError):
    category = ErrorCategory.PROVIDER
    default_code = "provider.unavailable"
    default_message = "An upstream model provider failed."
    retryable = True


class DatabaseError(AppError):
    category = ErrorCategory.DATABASE
    default_code = "database.failure"
    default_message = "A persistence operation failed."
    retryable = True


class RetrievalError(AppError):
    category = ErrorCategory.RETRIEVAL
    default_code = "retrieval.failure"
    default_message = "Knowledge retrieval failed."
    retryable = True


class RateLimitError(AppError):
    category = ErrorCategory.RATE_LIMIT
    default_code = "rate_limit.exceeded"
    default_message = "Rate limit exceeded. Retry later."
    retryable = True


class InternalError(AppError):
    category = ErrorCategory.INTERNAL
    default_code = "internal.error"
    default_message = "An unexpected internal error occurred."
    retryable = False
