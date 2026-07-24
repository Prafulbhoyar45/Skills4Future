"""Evaluation results (EDD E24, §9; AIEO §6/§7 metrics).

Outcome of an AI eval run (offline gold-set or prod sample). Records the version tuple
under test so regressions are attributable (AIEO §11). Storage only — no eval logic.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.base import Base
from app.infrastructure.persistence.enums import EvaluationStatus, EvaluationType
from app.infrastructure.persistence.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.infrastructure.persistence.types import pg_enum


class EvaluationResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A single AI evaluation run + its metrics (EDD E24 / AIEO §6)."""

    __tablename__ = "evaluation_results"
    __table_args__ = (
        Index("ix_evaluation_results_created_at", "created_at"),
        Index("ix_evaluation_results_language", "language"),
    )

    run_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    eval_type: Mapped[EvaluationType] = mapped_column(
        pg_enum(EvaluationType, "evaluation_type"), nullable=False
    )
    status: Mapped[EvaluationStatus] = mapped_column(
        pg_enum(EvaluationStatus, "evaluation_status"),
        default=EvaluationStatus.PENDING,
        nullable=False,
    )
    dataset_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)

    # Version tuple under test (AIEO §11) — nullable references kept as refs (snapshot).
    prompt_version_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("prompt_versions.id", ondelete="SET NULL"), nullable=True
    )
    kb_version_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("kb_versions.id", ondelete="SET NULL"), nullable=True
    )
    model_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # Metric bundle (AIEO §7): grounded_accuracy, faithfulness, citation_precision/recall,
    # retrieval_precision/recall, hallucination_rate, abstention_correctness, etc.
    metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
