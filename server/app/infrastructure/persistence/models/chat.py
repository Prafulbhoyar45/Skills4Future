"""Chat data model (EDD E10–E12, §7 Chat Data Model).

Entities: ChatSession (Conversation), Message, ConversationMemory.

Design notes (frozen EDD):
* **Partitioning:** ``chat_sessions`` and ``messages`` are declared as very-high-volume,
  time-ordered entities and are range-partitioned by ``created_at`` in production
  (EDD §4/§7). SQLAlchemy models the logical table; the partitioning DDL is applied in
  the migration layer (documented as a placeholder — this phase does not create live
  partitions). See migrations/README.
* **Provenance:** assistant messages link to Citation / RetrievalLog / ProviderUsage /
  PromptVersion (defined in their modules) to make every answer reconstructable
  (EDD §10, grounded-or-abstain invariant).
* **Soft delete + memory isolation** per EDD §7. No conversation logic here.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import (
    AnswerOutcome,
    ChannelType,
    ConversationStatus,
    MessageRole,
)
from app.infrastructure.persistence.mixins import (
    SoftDeleteMixin,
    TenantScopedMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.infrastructure.persistence.types import pg_enum

if TYPE_CHECKING:
    from app.infrastructure.persistence.models.identity import User
    from app.infrastructure.persistence.models.interaction import (
        Citation,
        Escalation,
        Feedback,
        RetrievalLog,
    )


class ChatSession(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, TenantScopedMixin, Base
):
    """A multi-turn conversation (EDD E10). Range-partitioned by created_at in prod."""

    __tablename__ = "chat_sessions"
    __table_args__ = (
        Index("ix_chat_sessions_user_id_created_at", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str | None] = mapped_column(String(300), nullable=True)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)  # active language
    channel: Mapped[ChannelType] = mapped_column(
        pg_enum(ChannelType, "channel_type"), default=ChannelType.WEB, nullable=False
    )
    status: Mapped[ConversationStatus] = mapped_column(
        pg_enum(ConversationStatus, "conversation_status"),
        default=ConversationStatus.ACTIVE,
        nullable=False,
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="chat_session",
        cascade="all, delete-orphan",
        order_by="Message.sequence",
        lazy="noload",
    )
    memory: Mapped["ConversationMemory | None"] = relationship(
        back_populates="chat_session",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="noload",
    )
    user: Mapped["User"] = relationship(lazy="noload")


class Message(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A single turn within a conversation (EDD E11). Very-high-volume, partitioned."""

    __tablename__ = "messages"
    __table_args__ = (
        # Ordered turn retrieval within a conversation (EDD §4).
        Index("ix_messages_chat_session_id_sequence", "chat_session_id", "sequence", unique=True),
        Index("ix_messages_created_at", "created_at"),
    )

    chat_session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-based turn index
    role: Mapped[MessageRole] = mapped_column(pg_enum(MessageRole, "message_role"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)

    # --- Provenance for assistant turns (grounded-or-abstain) ---
    outcome: Mapped[AnswerOutcome | None] = mapped_column(
        pg_enum(AnswerOutcome, "answer_outcome"), nullable=True
    )
    confidence: Mapped[float | None] = mapped_column(nullable=True)  # Confidence Engine score
    kb_version_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("kb_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    prompt_version_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("prompt_versions.id", ondelete="SET NULL"),
        nullable=True,
    )

    chat_session: Mapped["ChatSession"] = relationship(back_populates="messages", lazy="joined")
    citations: Mapped[list["Citation"]] = relationship(
        back_populates="message", cascade="all, delete-orphan", lazy="noload"
    )
    retrieval_log: Mapped["RetrievalLog | None"] = relationship(
        back_populates="message", uselist=False, cascade="all, delete-orphan", lazy="noload"
    )
    feedback: Mapped["Feedback | None"] = relationship(
        back_populates="message", uselist=False, cascade="all, delete-orphan", lazy="noload"
    )
    escalation: Mapped["Escalation | None"] = relationship(
        back_populates="message", uselist=False, lazy="noload"
    )


class ConversationMemory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Rolling summary + memory state per conversation (EDD E12).

    Strictly session/user-scoped (no cross-user leakage — LLD §13.7). Memory
    generation logic is the AI phase; this is storage only.
    """

    __tablename__ = "conversation_memory"

    chat_session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Structured memory state (recent-turn pointers, resolved refs) — opaque JSON.
    state: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    chat_session: Mapped["ChatSession"] = relationship(back_populates="memory", lazy="joined")
