"""Document Intelligence API (AICD §4). THIN — authenticate → validate → call the already-verified
document engine → shape the response. No parsing/embedding/grounding logic lives here; it is all in
`app.ai.documents`, which is NOT modified.

Session ownership: every request is scoped to ``principal.user_id``; the engine's workspace isolates
per session, so no user can read another's documents. Uploads are ephemeral (TTL) — temporary
storage with automatic cleanup. Structured audit events are emitted for upload/delete/chat.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response, StreamingResponse

from app.ai.documents import UnsupportedDocumentError
from app.business.kb_retrieval import kb_snippets
from app.api.deps import SessionDep
from app.api.v1.dependencies import require_permissions
from app.api.v1.dependencies.services import (
    get_document_intelligence,
    get_document_workspace,
)
from app.api.v1.schemas.documents import (
    DocumentChatRequest,
    DocumentChatResponse,
    DocumentCitationSchema,
    DocumentListItem,
    DocumentListResponse,
    DocumentSummarizeRequest,
    DocumentUploadResponse,
    KbCitationSchema,
)
from app.api.v1.security import Principal
from app.config import get_settings
from app.logging import LogChannel, get_logger

# NOTE: the Knowledge router already owns `/documents/*` (governed KB document management). This
# feature — ephemeral, session-scoped *uploaded* documents — uses a distinct prefix so the two
# namespaces never collide.
router = APIRouter(prefix="/document-workspace", tags=["document-workspace"])
_log = get_logger(LogChannel.APPLICATION)

_ChatPrincipal = Annotated[Principal, Depends(require_permissions("chat.ask"))]


def _session_key(principal: Principal) -> str:
    return str(principal.user_id) if principal.user_id else "anonymous"


def _dominant_language(pages) -> str | None:
    # cheap heuristic on the first page's script (for the upload metadata only)
    text = pages[0].text if pages else ""
    dev = sum(1 for c in text if 0x0900 <= ord(c) <= 0x097F)
    guj = sum(1 for c in text if 0x0A80 <= ord(c) <= 0x0AFF)
    if guj > dev and guj > 0:
        return "gu"
    if dev > 0:
        return "hi"
    return "en" if text.strip() else None


@router.post("/upload", response_model=DocumentUploadResponse, summary="Upload a document")
async def upload_document(
    principal: _ChatPrincipal,
    file: Annotated[UploadFile, File()],
) -> DocumentUploadResponse:
    s = get_settings()
    data = await file.read()
    max_bytes = s.ai.document_max_upload_mb * 1024 * 1024
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="empty file")
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"file exceeds the {s.ai.document_max_upload_mb} MB limit",
        )
    ws = get_document_workspace()
    started = time.monotonic()
    try:
        parsed = await ws.add_document(_session_key(principal), file.filename or "document", data)
    except UnsupportedDocumentError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    elapsed_ms = int((time.monotonic() - started) * 1000)
    listing = {d["doc_id"]: d for d in ws.list_documents(_session_key(principal))}
    entry = listing.get(str(parsed.doc_id), {})
    _log.info("document.upload", extra={
        "event": "document.upload", "actor": _session_key(principal),
        "doc_id": str(parsed.doc_id), "doc_filename": parsed.name, "bytes": len(data),
        "pages": parsed.page_count, "scanned": parsed.scanned_image_only,
    })
    return DocumentUploadResponse(
        document_id=parsed.doc_id, filename=parsed.name, format=parsed.fmt.value,
        pages=parsed.page_count, chunks=int(entry.get("chunks", 0)), size_bytes=len(data),
        language=_dominant_language(parsed.pages),
        status="needs_ocr" if parsed.scanned_image_only else "ready",
        scanned_image_only=parsed.scanned_image_only, processing_time_ms=elapsed_ms,
    )


@router.get("", response_model=DocumentListResponse, summary="List uploaded documents")
async def list_documents(principal: _ChatPrincipal) -> DocumentListResponse:
    ws = get_document_workspace()
    return DocumentListResponse(documents=[
        DocumentListItem(
            document_id=uuid.UUID(d["doc_id"]), name=d["name"], format=d["format"],
            pages=d["pages"], chunks=d["chunks"], status=d["status"],
            scanned_image_only=d["scanned_image_only"],
        )
        for d in ws.list_documents(_session_key(principal))
    ])


@router.delete("/{document_id}", status_code=204, response_class=Response, summary="Delete a document")
async def delete_document(principal: _ChatPrincipal, document_id: uuid.UUID) -> Response:
    ws = get_document_workspace()
    removed = ws.delete_document(_session_key(principal), document_id)
    _log.info("document.delete", extra={
        "event": "document.delete", "actor": _session_key(principal),
        "doc_id": str(document_id), "removed": removed,
    })
    if not removed:
        raise HTTPException(status_code=404, detail="document not found in your session")
    return Response(status_code=204)


def _to_response(ans) -> DocumentChatResponse:
    return DocumentChatResponse(
        answer=ans.answer, source=ans.source.value, grounded=ans.grounded,
        abstained=ans.abstained, confidence=ans.confidence, language=ans.language,
        abstention_reason=ans.abstention_reason,
        citations=[DocumentCitationSchema(doc_name=c.doc_name, page=c.page, section=c.section,
                                          chunk_ref=c.chunk_ref, score=c.score) for c in ans.citations],
        kb_citations=[KbCitationSchema(chunk_id=c.chunk_id, document_id=c.document_id,
                                       kb_version_id=c.kb_version_id) for c in ans.kb_citations],
        provider=ans.provider, model=ans.model,
    )


@router.post("/chat", summary="Ask a question about uploaded document(s)")
async def document_chat(principal: _ChatPrincipal, body: DocumentChatRequest, session: SessionDep):
    di = get_document_intelligence()
    language = body.language or "en"
    if body.include_knowledge_base:
        snippets = await kb_snippets(session, principal.primary_role, body.question)
        ans = await di.answer_combined(_session_key(principal), body.question,
                                       kb_snippets=snippets, language=language, doc_ids=body.document_ids)
    else:
        ans = await di.answer(_session_key(principal), body.question,
                              language=language, doc_ids=body.document_ids)
    _log.info("document.chat", extra={
        "event": "document.chat", "actor": _session_key(principal), "source": ans.source.value,
        "grounded": ans.grounded, "citations": len(ans.citations),
    })
    resp = _to_response(ans)
    if not body.stream:
        return resp

    async def _events():
        # Stream the REAL computed answer (chunked) — the engine returns a complete grounded answer;
        # this delivers it progressively without fabricating token-level generation.
        yield _sse("metadata", {"source": resp.source, "language": resp.language})
        words = resp.answer.split(" ")
        for i in range(0, len(words), 10):
            yield _sse("delta", {"delta": " ".join(words[i:i + 10]) + " "})
        yield _sse("citations", {"citations": [c.model_dump(mode="json") for c in resp.citations]})
        yield _sse("done", {"source": resp.source, "confidence": resp.confidence,
                            "abstained": resp.abstained})

    return StreamingResponse(_events(), media_type="text/event-stream")


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/summarize", response_model=DocumentChatResponse,
             summary="Summarize uploaded document(s)")
async def summarize_document(principal: _ChatPrincipal, body: DocumentSummarizeRequest):
    di = get_document_intelligence()
    ans = await di.summarize(_session_key(principal), language=body.language or "en",
                             doc_ids=body.document_ids, style=body.style)
    return _to_response(ans)
