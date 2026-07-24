"""Document registration service (EDD §6, SRS FR-5).

Registers a document into the knowledge repository: validates, stores bytes, persists
the ``Document`` + an initial DRAFT ``DocumentVersion`` (attached to a working KB
version), records ownership/source/checksum/status, and dispatches ``DocumentRegistered``.

This is a knowledge-management use-case (NOT an AI capability, NOT an HTTP endpoint).
Parsing/chunking/embedding are later stages. Runs within the caller's Unit of Work.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.events import get_dispatcher
from app.infrastructure.persistence.models import Document
from app.knowledge.events import DocumentRegistered
from app.knowledge.metadata.schemas import DocumentMetadata
from app.knowledge.policies import format_for_mime
from app.knowledge.repositories import DocumentRepository, KnowledgeRepository
from app.knowledge.storage import build_storage_provider
from app.knowledge.storage.base import StorageProvider, UploadContext
from app.knowledge.validation import (
    DuplicateDetector,
    FileIntegrityValidator,
    FileSizeValidator,
    MetadataValidator,
    SupportedTypeValidator,
)
from app.knowledge.versioning import VersionManager


@dataclass
class RegistrationResult:
    status: str                                   # "registered" | "duplicate" | "rejected"
    document_id: uuid.UUID | None = None
    document_version_id: uuid.UUID | None = None
    checksum: str | None = None
    errors: list[str] = field(default_factory=list)


class DocumentRegistrationService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        storage: StorageProvider | None = None,
    ) -> None:
        self._session = session
        self._storage = storage or build_storage_provider()
        self._documents = DocumentRepository(session)
        self._kb = KnowledgeRepository(session)
        self._versions = VersionManager(session)
        self._dispatcher = get_dispatcher()

    async def register(
        self,
        context: UploadContext,
        metadata: DocumentMetadata,
        *,
        actor_id: uuid.UUID | None = None,
    ) -> RegistrationResult:
        # 1) Deterministic validation (size, type, integrity, metadata) — no AI.
        errors: list[str] = []
        for outcome in (
            FileSizeValidator().validate(context),
            SupportedTypeValidator().validate(context),
            FileIntegrityValidator().validate(context),
            MetadataValidator().validate(metadata),
        ):
            errors.extend(outcome.errors)
        if errors:
            return RegistrationResult(status="rejected", errors=errors)

        checksum = context.checksum()

        # 2) Duplicate detection (content-addressed).
        if await DuplicateDetector(self._documents).is_duplicate(checksum):
            return RegistrationResult(status="duplicate", checksum=checksum)

        # 3) Store bytes (outside the DB — EDD §2).
        stored = await self._storage.put(context)

        # 4) Persist Document (ownership/source/status via columns + audit fields).
        source_format = format_for_mime(context.content_type)
        assert source_format is not None  # guaranteed by SupportedTypeValidator
        document = Document(
            title=metadata.title,
            source_format=source_format,
            source_authority=metadata.source.source_authority,
            storage_ref=stored.storage_ref,
            tags=list(metadata.classification.tags),
            created_by=actor_id,
        )
        self._documents.add(document)
        await self._session.flush()

        # 5) Attach an initial DRAFT version to a working KB version.
        kb_version = await self._kb.get_active() or await self._latest_or_new_kb_version()
        version = await self._versions.create_document_version(
            document_id=document.id, kb_version_id=kb_version.id
        )

        # 6) Announce registration (AICD §10).
        await self._dispatcher.publish(
            DocumentRegistered(
                document_id=str(document.id),
                owner_id=str(actor_id) if actor_id else None,
                source_format=source_format.value,
                checksum=checksum,
                language=metadata.language.language,
            )
        )
        return RegistrationResult(
            status="registered",
            document_id=document.id,
            document_version_id=version.id,
            checksum=checksum,
        )

    async def _latest_or_new_kb_version(self):  # type: ignore[no-untyped-def]
        versions = await self._kb.list_versions()
        if versions:
            return versions[0]
        return await self._versions.create_kb_version(notes="auto-created working version")
