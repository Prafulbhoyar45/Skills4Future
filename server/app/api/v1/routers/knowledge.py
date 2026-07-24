"""Knowledge routers (AICD §4.4/§4.5). THIN — delegate to Phase 2.4 services. No embedding.

Registration, version listing, approval workflow, metadata/status/history, and upload
initialization. All logic lives in the knowledge services (Phase 2.4); routers only marshal.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import SessionDep
from app.api.v1.dependencies import require_permissions
from app.api.v1.schemas.knowledge import (
    ApprovalActionRequest,
    DocumentSchema,
    DocumentVersionSchema,
    KBVersionSchema,
    RegisterDocumentRequest,
    RegistrationResultSchema,
    UploadInitResponse,
)
from app.api.v1.security import Principal
from app.exceptions.errors import BusinessError, ValidationError
from app.infrastructure.persistence.enums import RoleType
from app.knowledge.approval import ApprovalService
from app.knowledge.documents import DocumentRegistrationService
from app.knowledge.metadata import (
    ClassificationMetadata,
    DocumentMetadata,
    LanguageMetadata,
    SourceMetadata,
)
from app.knowledge.policies import format_for_mime, max_file_size_bytes
from app.knowledge.repositories import (
    DocumentRepository,
    DocumentVersionRepository,
    KnowledgeRepository,
)
from app.knowledge.storage.base import UploadContext
from app.knowledge.versioning import VersionManager
from app.knowledge.workflow import WorkflowTransitionError

router = APIRouter(tags=["knowledge"])

_KB_MANAGE = require_permissions("kb.manage")


@router.post(
    "/documents/init",
    response_model=UploadInitResponse,
    operation_id="initDocumentUpload",
    summary="Initialize a document upload",
)
async def init_upload(
    principal: Annotated[Principal, Depends(_KB_MANAGE)],
) -> UploadInitResponse:
    from app.config import get_settings

    return UploadInitResponse(
        reservation_id=uuid.uuid4(),
        max_file_size_bytes=max_file_size_bytes(),
        supported_formats=get_settings().knowledge.supported_formats,
    )


@router.post(
    "/documents",
    response_model=RegistrationResultSchema,
    operation_id="registerDocument",
    summary="Register a document",
)
async def register_document(
    body: RegisterDocumentRequest,
    session: SessionDep,
    principal: Annotated[Principal, Depends(_KB_MANAGE)],
) -> RegistrationResultSchema:
    fmt = format_for_mime(body.content_type)
    if fmt is None:
        raise ValidationError(f"Unsupported content type '{body.content_type}'.")
    metadata = DocumentMetadata(
        title=body.title,
        source=SourceMetadata(source_format=fmt, source_authority=body.source_authority),
        classification=ClassificationMetadata(
            role_scopes=[RoleType(r) for r in body.role_scopes], tags=body.tags
        ),
        language=LanguageMetadata(language=body.language),
    )
    context = UploadContext(
        filename=body.title,
        content_type=body.content_type,
        data=body.decoded(),
        owner_id=str(principal.user_id) if principal.user_id else None,
    )
    result = await DocumentRegistrationService(session).register(
        context, metadata, actor_id=principal.user_id
    )
    return RegistrationResultSchema(
        status=result.status,
        document_id=result.document_id,
        document_version_id=result.document_version_id,
        errors=result.errors,
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentSchema,
    operation_id="getDocument",
    summary="Document status/metadata",
)
async def get_document(
    document_id: uuid.UUID,
    session: SessionDep,
    principal: Annotated[Principal, Depends(_KB_MANAGE)],
) -> DocumentSchema:
    doc = await DocumentRepository(session).get(document_id)
    if doc is None:
        raise BusinessError("Document not found.", code="business.not_found")
    return DocumentSchema(
        id=doc.id,
        title=doc.title,
        source_format=doc.source_format.value,
        storage_ref=doc.storage_ref,
        created_at=doc.created_at,
    )


@router.get(
    "/documents/{document_id}/versions",
    response_model=list[DocumentVersionSchema],
    operation_id="listDocumentVersions",
    summary="Document history",
)
async def list_versions(
    document_id: uuid.UUID,
    session: SessionDep,
    principal: Annotated[Principal, Depends(_KB_MANAGE)],
) -> list[DocumentVersionSchema]:
    versions = await DocumentVersionRepository(session).list_by_document(document_id)
    return [
        DocumentVersionSchema(
            id=v.id, kb_version_id=v.kb_version_id, state=v.state.value, approved_at=v.approved_at
        )
        for v in versions
    ]


@router.post(
    "/document-versions/{version_id}/transition",
    response_model=DocumentVersionSchema,
    operation_id="transitionDocumentVersion",
    summary="Approval workflow transition",
)
async def transition_version(
    version_id: uuid.UUID,
    body: ApprovalActionRequest,
    session: SessionDep,
    principal: Annotated[Principal, Depends(_KB_MANAGE)],
) -> DocumentVersionSchema:
    version = await DocumentVersionRepository(session).get(version_id)
    if version is None:
        raise BusinessError("Document version not found.", code="business.not_found")
    service = ApprovalService(session)
    dispatch = {
        "submit_for_review": service.submit_for_review,
        "approve": service.approve,
        "reject": lambda v, actor_id: service.reject(v, actor_id=actor_id, reason=body.reason),
        "archive": service.archive,
    }
    action = dispatch.get(body.action)
    if action is None:
        raise ValidationError(f"Unknown action '{body.action}'.")
    try:
        if body.action == "reject":
            await action(version, principal.user_id)  # type: ignore[misc]
        else:
            await action(version, actor_id=principal.user_id)  # type: ignore[misc]
    except WorkflowTransitionError as exc:
        raise BusinessError(str(exc), code="business.invalid_transition") from exc
    return DocumentVersionSchema(
        id=version.id,
        kb_version_id=version.kb_version_id,
        state=version.state.value,
        approved_at=version.approved_at,
    )


@router.get(
    "/kb-versions",
    response_model=list[KBVersionSchema],
    operation_id="listKbVersions",
    summary="List KB versions",
)
async def list_kb_versions(
    session: SessionDep,
    principal: Annotated[Principal, Depends(_KB_MANAGE)],
) -> list[KBVersionSchema]:
    versions = await KnowledgeRepository(session).list_versions()
    return [
        KBVersionSchema(
            id=v.id, version_number=v.version_number, is_active=v.is_active, created_at=v.created_at
        )
        for v in versions
    ]


@router.post(
    "/kb-versions",
    response_model=KBVersionSchema,
    status_code=201,
    operation_id="createKbVersion",
    summary="Create a KB version",
)
async def create_kb_version(
    session: SessionDep,
    principal: Annotated[Principal, Depends(_KB_MANAGE)],
) -> KBVersionSchema:
    version = await VersionManager(session).create_kb_version(notes="created via API")
    return KBVersionSchema(
        id=version.id,
        version_number=version.version_number,
        is_active=version.is_active,
        created_at=version.created_at,
    )
