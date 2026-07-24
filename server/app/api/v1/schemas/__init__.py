"""API v1 DTOs (AICD §11). Strict Pydantic v2. Errors reuse the canonical ErrorEnvelope."""

from app.api.v1.schemas.chat import (
    ChatFeedbackRequest,
    ChatRequest,
    ChatResponse,
    CitationSchema,
    FeedbackResponse,
)
from app.api.v1.schemas.common import PageMeta, PrincipalSchema
from app.api.v1.schemas.conversations import ConversationSchema, MessageSchema
from app.api.v1.schemas.knowledge import (
    ApprovalActionRequest,
    DocumentSchema,
    DocumentVersionSchema,
    KBVersionSchema,
    RegisterDocumentRequest,
    RegistrationResultSchema,
    UploadInitResponse,
)

__all__ = [
    "ChatRequest",
    "ChatResponse",
    "CitationSchema",
    "ChatFeedbackRequest",
    "FeedbackResponse",
    "ConversationSchema",
    "MessageSchema",
    "PageMeta",
    "PrincipalSchema",
    "RegisterDocumentRequest",
    "RegistrationResultSchema",
    "UploadInitResponse",
    "DocumentSchema",
    "DocumentVersionSchema",
    "KBVersionSchema",
    "ApprovalActionRequest",
]
