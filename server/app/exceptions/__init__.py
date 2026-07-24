"""Error-handling foundation (LLD §11 + AICD §12).

Exposes the domain exception hierarchy and the canonical error envelope. The
middleware that maps exceptions → HTTP responses is added in the Backend/API phase
(AICD §12); this package defines the contract those layers will map to.

Key invariant carried from the architecture: **abstention is NOT an error**. A
"no grounded answer" outcome is a valid successful result (AICD §12, 200) and is
therefore modeled in the AI/domain result types in a later phase — never here.
"""

from app.exceptions.error_response import ErrorDetail, ErrorEnvelope
from app.exceptions.errors import (
    AIError,
    AppError,
    AuthenticationError,
    AuthorizationError,
    BusinessError,
    DatabaseError,
    ErrorCategory,
    InternalError,
    ProviderError,
    RateLimitError,
    RetrievalError,
    ValidationError,
)

__all__ = [
    "AIError",
    "AppError",
    "AuthenticationError",
    "AuthorizationError",
    "BusinessError",
    "DatabaseError",
    "ErrorCategory",
    "ErrorDetail",
    "ErrorEnvelope",
    "InternalError",
    "ProviderError",
    "RateLimitError",
    "RetrievalError",
    "ValidationError",
]
