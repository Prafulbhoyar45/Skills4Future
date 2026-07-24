"""Enterprise enumerations (EDD §3, §5, §6, §8, §9, §10).

Each enum is a ``str, Enum`` so values are stable, human-readable strings persisted
via native PostgreSQL enum types (named, so Alembic manages them). Values mirror the
frozen architecture vocabulary exactly — do not rename (carried verbatim across tiers,
LLD §16). New members are additive.

These are pure value definitions — no logic.
"""

from __future__ import annotations

from enum import Enum


class RoleType(str, Enum):
    """Canonical user roles (EDD §8 / SRS §9). Fixed set of four + reserved support."""

    STUDENT = "student"
    TRAINER = "trainer"
    ADMINISTRATOR = "administrator"
    STAKEHOLDER = "stakeholder"
    # Reserved: escalation handler (SRS gap / ARB OI-7). Present so RBAC seed is stable.
    SUPPORT_AGENT = "support_agent"


class KnowledgeLifecycleState(str, Enum):
    """KB document/version lifecycle (EDD §6 / HLD §8). Only APPROVED is retrievable."""

    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SUPERSEDED = "superseded"
    EXPIRED = "expired"


class DocumentSourceFormat(str, Enum):
    """Ingested source formats (EDD §6 / FR-5.1)."""

    PDF = "pdf"
    DOCX = "docx"
    HTML = "html"
    TEXT = "text"
    FAQ = "faq"
    OCR = "ocr"  # reserved (AIEO §16 future)


class ProviderType(str, Enum):
    """LLM providers behind the provider abstraction (AIEO §3 / NFR-15)."""

    GEMINI = "gemini"
    CLAUDE = "claude"
    OPENAI = "openai"
    OLLAMA = "ollama"
    GROK = "grok"          # xAI Grok / OpenAI-compatible (also serves Groq Cloud via base_url)


class ProviderCapability(str, Enum):
    """Provider capability classes for routing metadata (AIEO §3)."""

    CHAT = "chat"
    EMBEDDING = "embedding"
    RERANK = "rerank"
    VISION = "vision"  # reserved


class MessageRole(str, Enum):
    """Turn author within a conversation (EDD §7)."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class AnswerOutcome(str, Enum):
    """Assistant turn outcome (grounded-or-abstain — SRS FR-2.4 / AICD §12).

    Persisted so provenance records WHY a turn answered or abstained. Abstention is a
    first-class successful outcome, never an error.
    """

    ANSWERED = "answered"
    ABSTAINED = "abstained"
    REFUSED = "refused"  # out-of-scope refusal (FR-3.3)


class ChannelType(str, Enum):
    """Conversation channel (EDD §7). Web now; others reserved (AIEO §16)."""

    WEB = "web"
    WHATSAPP = "whatsapp"
    EMAIL = "email"
    VOICE = "voice"


class ConversationStatus(str, Enum):
    """Session lifecycle (EDD §7)."""

    ACTIVE = "active"
    IDLE = "idle"
    CLOSED = "closed"
    EXPIRED = "expired"


class FeedbackRating(str, Enum):
    """User rating on an answer (EDD §7 / FR-4.4)."""

    UP = "up"
    DOWN = "down"


class EscalationStatus(str, Enum):
    """Escalation record lifecycle (EDD §7 / FR-4)."""

    OPEN = "open"
    ASSIGNED = "assigned"
    RESOLVED = "resolved"
    CLOSED = "closed"


class AuditEventType(str, Enum):
    """Audit event classes (EDD §10 / FR-8)."""

    INTERACTION = "interaction"        # a chat Q&A (question, answer, sources, version)
    ADMIN_ACTION = "admin_action"      # content approval, role change, etc.
    SECURITY = "security"              # authn/authz decision, injection block
    SYSTEM = "system"                  # lifecycle events


class EvaluationType(str, Enum):
    """Evaluation mode (AIEO §6)."""

    OFFLINE = "offline"
    ONLINE = "online"


class EvaluationStatus(str, Enum):
    """Evaluation run lifecycle (AIEO §6 / EDD §9)."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ApiKeyStatus(str, Enum):
    """API key lifecycle (EDD §8)."""

    ACTIVE = "active"
    REVOKED = "revoked"


class NotificationStatus(str, Enum):
    """Notification delivery lifecycle (EDD §7 optional)."""

    PENDING = "pending"
    SENT = "sent"
    READ = "read"
    FAILED = "failed"


class ConfigValueType(str, Enum):
    """Typed system-configuration value kinds (EDD §9)."""

    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    JSON = "json"
