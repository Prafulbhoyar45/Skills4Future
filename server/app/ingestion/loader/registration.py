"""Registration loader (Phase 3.2 §2). Drives the EXISTING DocumentRegistrationService.

Does NOT re-implement registration/storage/dedup — it maps each manifest entry to an
``UploadContext`` + ``DocumentMetadata`` and calls the frozen service, which handles validation,
checksum, content-addressed dedup, storage, and DRAFT version creation. Idempotent: a re-run of an
unchanged bundle returns ``duplicate`` (content-addressed) and is skipped.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.persistence.enums import DocumentSourceFormat, RoleType
from app.ingestion.loader.manifest_reader import ManifestEntry
from app.ingestion.loader.near_duplicates import KnowledgeBaseDeduplicator
from app.knowledge.documents import DocumentRegistrationService
from app.knowledge.metadata import (
    ClassificationMetadata,
    DocumentMetadata,
    LanguageMetadata,
    SourceMetadata,
)
from app.knowledge.storage.base import UploadContext

# Public program content is visible to all roles (role-scoped retrieval still enforced at query).
PUBLIC_ROLE_SCOPES = [
    RoleType.STUDENT,
    RoleType.TRAINER,
    RoleType.ADMINISTRATOR,
    RoleType.STAKEHOLDER,
]


@dataclass
class RegistrationOutcome:
    entry: ManifestEntry
    status: str  # registered | duplicate | rejected
    document_id: uuid.UUID | None
    document_version_id: uuid.UUID | None
    errors: list[str]


class RegistrationLoader:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._service = DocumentRegistrationService(session)

    async def register(
        self,
        entries: list[ManifestEntry],
        *,
        owner_id: uuid.UUID | None = None,
        role_scopes: list[RoleType] | None = None,
        detect_near_duplicates: bool = True,
    ) -> list[RegistrationOutcome]:
        """Register manifest entries.

        ``detect_near_duplicates`` (RC1 remediation H-3) rejects documents that are semantically
        the same knowledge as something already indexed — e.g. a PDF re-capture of a page already
        ingested from the website. The content-hash dedup inside the registration service cannot
        see these, because the bytes differ. Skipping here happens BEFORE chunking/embedding, so
        no duplicate vectors are ever created. Set ``False`` to restore the previous behaviour.
        """
        roles = role_scopes or PUBLIC_ROLE_SCOPES
        outcomes: list[RegistrationOutcome] = []
        near_dupes = (
            await KnowledgeBaseDeduplicator.load(self._session) if detect_near_duplicates else None
        )
        for entry in entries:
            if near_dupes is not None:
                match = near_dupes.find_duplicate(entry.markdown)
                if match is not None:
                    outcomes.append(
                        RegistrationOutcome(
                            entry=entry,
                            status="duplicate",
                            document_id=None,
                            document_version_id=None,
                            errors=[
                                f"near-duplicate of '{match.title}' "
                                f"(similarity {match.similarity:.2f}) — skipped before embedding"
                            ],
                        )
                    )
                    continue
            metadata = DocumentMetadata(
                title=entry.title,
                source=SourceMetadata(
                    source_format=DocumentSourceFormat.TEXT,  # normalized Markdown content
                    source_authority=entry.metadata.get("source"),
                    origin_reference=entry.canonical_url,
                ),
                classification=ClassificationMetadata(
                    role_scopes=roles,
                    topic=entry.category,
                    tags=entry.metadata.get("metadata", {}).get("keywords", []),
                ),
                language=LanguageMetadata(language=entry.language),
            )
            context = UploadContext(
                filename=entry.title,
                content_type="text/markdown",
                data=entry.markdown.encode("utf-8"),
                owner_id=str(owner_id) if owner_id else None,
                source=entry.metadata.get("source"),
            )
            result = await self._service.register(context, metadata, actor_id=owner_id)
            if near_dupes is not None and result.status == "registered":
                # Track accepted documents so near-duplicates INSIDE the same batch are caught too.
                near_dupes.add(str(result.document_id), entry.title, entry.markdown)
            outcomes.append(
                RegistrationOutcome(
                    entry=entry,
                    status=result.status,
                    document_id=result.document_id,
                    document_version_id=result.document_version_id,
                    errors=result.errors,
                )
            )
        return outcomes


__all__ = ["PUBLIC_ROLE_SCOPES", "RegistrationLoader", "RegistrationOutcome"]
