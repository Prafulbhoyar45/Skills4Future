"""Model registry (EDD §3).

Imports EVERY entity so that:
* SQLAlchemy can resolve string-based relationships at mapper-configuration time.
* Alembic autogenerate sees the full metadata (``Base.metadata``).

Import order is arranged so FK-referenced tables are defined; SQLAlchemy resolves
relationships lazily, but importing all modules here guarantees completeness.

This module contains NO logic — it is the aggregation point for the schema.
"""

from __future__ import annotations

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.models.analytics import AnalyticsRollup, ContentGap

# Audit, provider, evaluation, governance, analytics, notification
from app.infrastructure.persistence.models.audit import AuditLog

# Chat
from app.infrastructure.persistence.models.chat import (
    ChatSession,
    ConversationMemory,
    Message,
)
from app.infrastructure.persistence.models.evaluation import EvaluationResult
from app.infrastructure.persistence.models.governance import FeatureFlag, SystemConfiguration

# Identity & security
from app.infrastructure.persistence.models.identity import (
    AuthCredential,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)

# Interaction provenance & signals
from app.infrastructure.persistence.models.interaction import (
    Citation,
    Escalation,
    Feedback,
    RetrievalLog,
)

# Knowledge & vector
from app.infrastructure.persistence.models.knowledge import (
    Chunk,
    ChunkMetadata,
    Document,
    DocumentVersion,
    Embedding,
    KnowledgeBaseVersion,
)
from app.infrastructure.persistence.models.language import LanguageMetadata
from app.infrastructure.persistence.models.notification import Notification

# Prompt
from app.infrastructure.persistence.models.prompt import PromptVersion
from app.infrastructure.persistence.models.provider import ProviderUsage
from app.infrastructure.persistence.models.session import ApiKey, RefreshToken, Session

# Reference data / roots
from app.infrastructure.persistence.models.tenant import Tenant

__all__ = [
    "AnalyticsRollup",
    "ApiKey",
    # audit/analytics/etc
    "AuditLog",
    "AuthCredential",
    "Base",
    # chat
    "ChatSession",
    "Chunk",
    "ChunkMetadata",
    # interaction
    "Citation",
    "ContentGap",
    "ConversationMemory",
    "Document",
    "DocumentVersion",
    "Embedding",
    "Escalation",
    "EvaluationResult",
    "FeatureFlag",
    "Feedback",
    # knowledge
    "KnowledgeBaseVersion",
    "LanguageMetadata",
    "Message",
    "Notification",
    "Permission",
    # prompt
    "PromptVersion",
    "ProviderUsage",
    "RefreshToken",
    "RetrievalLog",
    "Role",
    "RolePermission",
    "Session",
    "SystemConfiguration",
    # roots
    "Tenant",
    # identity
    "User",
    "UserRole",
]
