"""Knowledge workers (AICD §9). Infrastructure only — no embedding worker.

Concrete workers subclass the Phase 2.3 ``Worker`` base (inheriting retry + DLQ +
graceful-shutdown semantics). Registration/Validation/Version workers are functional
skeletons that open a Unit of Work and delegate to the knowledge services; Parsing and
Normalization workers are PLACEHOLDERS (the parsing/normalization pipeline runs here in a
later phase, alongside ingestion).

These are queue-consumer definitions; the queue runtime that feeds them is wired in the
Infrastructure phase.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.infrastructure.persistence.engine import get_sessionmaker
from app.knowledge.documents import DocumentRegistrationService
from app.knowledge.metadata.schemas import DocumentMetadata
from app.knowledge.storage.base import UploadContext
from app.knowledge.versioning import VersionManager
from workers.base import Worker, WorkerContext


@dataclass
class RegistrationJob:
    context: UploadContext
    metadata: DocumentMetadata
    actor_id: uuid.UUID | None = None


@dataclass
class VersionJob:
    notes: str | None = None


class RegistrationWorker(Worker[RegistrationJob]):
    """Registers a document (delegates to DocumentRegistrationService)."""

    name = "knowledge.registration"

    async def handle(self, payload: RegistrationJob, context: WorkerContext) -> None:
        async with get_sessionmaker()() as session:
            service = DocumentRegistrationService(session)
            result = await service.register(
                payload.context, payload.metadata, actor_id=payload.actor_id
            )
            if result.status == "rejected":
                raise ValueError(f"registration rejected: {result.errors}")
            await session.commit()


class ValidationWorker(Worker[uuid.UUID]):
    """Re-validates integrity of a stored document version (structural check)."""

    name = "knowledge.validation"

    async def handle(self, payload: uuid.UUID, context: WorkerContext) -> None:
        # Foundation: a hook point. Full re-validation (checksum vs. storage) is wired
        # when the storage-read path is finalized. No-op placeholder body kept minimal.
        return None


class VersionWorker(Worker[VersionJob]):
    """Creates a new KB version (delegates to VersionManager)."""

    name = "knowledge.version"

    async def handle(self, payload: VersionJob, context: WorkerContext) -> None:
        async with get_sessionmaker()() as session:
            await VersionManager(session).create_kb_version(notes=payload.notes)
            await session.commit()


class ParsingWorker(Worker[uuid.UUID]):
    """PLACEHOLDER — document parsing pipeline (later phase, with ingestion)."""

    name = "knowledge.parsing"

    async def handle(self, payload: uuid.UUID, context: WorkerContext) -> None:  # noqa: ARG002
        raise NotImplementedError("Parsing worker is implemented in the ingestion phase")


class NormalizationWorker(Worker[uuid.UUID]):
    """PLACEHOLDER — content normalization pipeline (later phase)."""

    name = "knowledge.normalization"

    async def handle(self, payload: uuid.UUID, context: WorkerContext) -> None:  # noqa: ARG002
        raise NotImplementedError("Normalization worker is implemented in the ingestion phase")


def register_knowledge_workers(registry) -> None:  # type: ignore[no-untyped-def]
    """Register all knowledge workers with the framework registry (AICD §9)."""
    for worker in (
        RegistrationWorker(),
        ValidationWorker(),
        VersionWorker(),
        ParsingWorker(),
        NormalizationWorker(),
    ):
        registry.register(worker)
