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

# Reference data / roots
from app.infrastructure.persistence.models.tenant import Tenant
from app.infrastructure.persistence.models.language import LanguageMetadata

# Identity & security
from app.infrastructure.persistence.models.identity import (
    AuthCredential,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)
from app.infrastructure.persistence.models.session import ApiKey, RefreshToken, Session

# Knowledge & vector
from app.infrastructure.persistence.models.knowledge import (
    Chunk,
    ChunkMetadata,
    Document,
    DocumentVersion,
    Embedding,
    KnowledgeBaseVersion,
)

# Prompt
from app.infrastructure.persistence.models.prompt import PromptVersion

# Chat
from app.infrastructure.persistence.models.chat import (
    ChatSession,
    ConversationMemory,
    Message,
)

# Interaction provenance & signals
from app.infrastructure.persistence.models.interaction import (
    Citation,
    Escalation,
    Feedback,
    RetrievalLog,
)

# Audit, provider, evaluation, governance, analytics, notification
from app.infrastructure.persistence.models.audit import AuditLog
from app.infrastructure.persistence.models.provider import ProviderUsage
from app.infrastructure.persistence.models.evaluation import EvaluationResult
from app.infrastructure.persistence.models.governance import FeatureFlag, SystemConfiguration
from app.infrastructure.persistence.models.analytics import AnalyticsRollup, ContentGap
from app.infrastructure.persistence.models.notification import Notification

__all__ = [
    "Base",
    # roots
    "Tenant",
    "LanguageMetadata",
    # identity
    "User",
    "Role",
    "Permission",
    "RolePermission",
    "UserRole",
    "AuthCredential",
    "Session",
    "RefreshToken",
    "ApiKey",
    # knowledge
    "KnowledgeBaseVersion",
    "Document",
    "DocumentVersion",
    "Chunk",
    "Embedding",
    "ChunkMetadata",
    # prompt
    "PromptVersion",
    # chat
    "ChatSession",
    "Message",
    "ConversationMemory",
    # interaction
    "Citation",
    "RetrievalLog",
    "Feedback",
    "Escalation",
    # audit/analytics/etc
    "AuditLog",
    "ProviderUsage",
    "EvaluationResult",
    "SystemConfiguration",
    "FeatureFlag",
    "AnalyticsRollup",
    "ContentGap",
    "Notification",
]
