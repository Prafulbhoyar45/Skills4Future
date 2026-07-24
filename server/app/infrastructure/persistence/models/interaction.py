"""Interaction provenance & user-signal entities (EDD E19, E20, E21, E32, §7, §9, §10).

Entities: Citation (provenance join), RetrievalLog (retrieval snapshot),
Feedback (rating), Escalation (handoff).

Citation is the **provenance join** binding an assistant Message to the exact Chunks +
KB version used — the persistence expression of "citation-required" (EDD §3, FR-2.5/2.6).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import EscalationStatus, FeedbackRating
from app.infrastructure.persistence.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.infrastructure.persistence.types import pg_enum

if TYPE_CHECKING:
    from app.infrastructure.persistence.models.chat import Message
    from app.infrastructure.persistence.models.identity import User
    from app.infrastructure.persistence.models.knowledge import Chunk


class Citation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Links an assistant Message to a source Chunk + KB version (EDD E19)."""

    __tablename__ = "citations"
    __table_args__ = (
        UniqueConstraint("message_id", "chunk_id", name="uq_citations_message_id_chunk_id"),
        Index("ix_citations_message_id", "message_id"),
    )

    message_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("chunks.id", ondelete="RESTRICT"), nullable=False
    )
    kb_version_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("kb_versions.id", ondelete="RESTRICT"), nullable=False
    )
    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)

    message: Mapped[Message] = relationship(back_populates="citations", lazy="joined")
    chunk: Mapped[Chunk] = relationship(back_populates="citations", lazy="noload")


class RetrievalLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Per-message retrieval decision snapshot (EDD E32, §10 retrieval channel).

    Stores the filters applied, candidate ids + scores, rerank order, and the grounding
    decision so retrieval behavior is reconstructable. Range-partitioned by created_at
    in prod (EDD §4). Snapshot fields are JSONB (self-contained, survive deletes).
    """

    __tablename__ = "retrieval_logs"
    __table_args__ = (Index("ix_retrieval_logs_created_at", "created_at"),)

    message_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    filters: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # role/lang/date filters
    candidates: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # ids + scores + rerank
    grounding_passed: Mapped[bool | None] = mapped_column(nullable=True)  # gate decision
    top_score: Mapped[float | None] = mapped_column(nullable=True)

    message: Mapped[Message] = relationship(back_populates="retrieval_log", lazy="joined")


class Feedback(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """User rating/comment on an answer (EDD E20 / FR-4.4)."""

    __tablename__ = "feedback"
    __table_args__ = (
        UniqueConstraint("message_id", "user_id", name="uq_feedback_message_id_user_id"),
        Index("ix_feedback_created_at", "created_at"),
    )

    message_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rating: Mapped[FeedbackRating] = mapped_column(
        pg_enum(FeedbackRating, "feedback_rating"), nullable=False
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    message: Mapped[Message] = relationship(back_populates="feedback", lazy="joined")
    user: Mapped[User] = relationship(lazy="noload")


class Escalation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Captured unanswered/handoff item (EDD E21 / FR-4).

    Assignee references a user with the reserved SUPPORT_AGENT role (ARB OI-7).
    """

    __tablename__ = "escalations"
    __table_args__ = (
        Index("ix_escalations_status", "status"),
        Index("ix_escalations_created_at", "created_at"),
    )

    message_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )
    chat_session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[EscalationStatus] = mapped_column(
        pg_enum(EscalationStatus, "escalation_status"),
        default=EscalationStatus.OPEN,
        nullable=False,
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)  # captured question + context
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    message: Mapped[Message] = relationship(back_populates="escalation", lazy="noload")
