"""Registration + versioning + workflow + repository integration tests (Phase 2.4).

All ``@pytest.mark.db`` — run against a live PostgreSQL (skipped otherwise). Exercise the
knowledge foundation end-to-end WITHOUT any AI: register → version → approve.
"""

from __future__ import annotations

import pytest

from app.infrastructure.persistence.enums import DocumentSourceFormat, KnowledgeLifecycleState
from app.knowledge.approval import ApprovalService
from app.knowledge.documents import DocumentRegistrationService
from app.knowledge.metadata import DocumentMetadata, SourceMetadata
from app.knowledge.repositories import DocumentRepository, DocumentVersionRepository
from app.knowledge.storage.base import UploadContext
from app.knowledge.storage.local import LocalStorageProvider


def _meta() -> DocumentMetadata:
    return DocumentMetadata(
        title="Program Handbook",
        source=SourceMetadata(
            source_format=DocumentSourceFormat.TEXT, source_authority="program-office"
        ),
    )


@pytest.mark.db
async def test_register_document(db_session, tmp_path) -> None:  # type: ignore[no-untyped-def]
    storage = LocalStorageProvider(str(tmp_path))
    service = DocumentRegistrationService(db_session, storage=storage)
    ctx = UploadContext(
        filename="h.txt", content_type="text/plain", data=b"Welcome to Skills4Future."
    )

    result = await service.register(ctx, _meta())
    await db_session.commit()

    assert result.status == "registered"
    assert result.document_id is not None
    doc = await DocumentRepository(db_session).get(result.document_id)
    assert doc is not None and doc.title == "Program Handbook"


@pytest.mark.db
async def test_duplicate_detection(db_session, tmp_path) -> None:  # type: ignore[no-untyped-def]
    storage = LocalStorageProvider(str(tmp_path))
    service = DocumentRegistrationService(db_session, storage=storage)
    ctx = UploadContext(filename="d.txt", content_type="text/plain", data=b"identical bytes")

    first = await service.register(ctx, _meta())
    await db_session.commit()
    second = await service.register(ctx, _meta())

    assert first.status == "registered"
    assert second.status == "duplicate"


@pytest.mark.db
async def test_approval_workflow_transitions(db_session, tmp_path) -> None:  # type: ignore[no-untyped-def]
    storage = LocalStorageProvider(str(tmp_path))
    service = DocumentRegistrationService(db_session, storage=storage)
    result = await service.register(
        UploadContext(filename="w.txt", content_type="text/plain", data=b"content for workflow"),
        _meta(),
    )
    await db_session.flush()

    versions = DocumentVersionRepository(db_session)
    version = await versions.get(result.document_version_id)
    assert version.state is KnowledgeLifecycleState.DRAFT

    approvals = ApprovalService(db_session)
    await approvals.submit_for_review(version)
    assert version.state is KnowledgeLifecycleState.PENDING_APPROVAL
    await approvals.approve(version)
    assert version.state is KnowledgeLifecycleState.APPROVED
    assert version.approved_at is not None
