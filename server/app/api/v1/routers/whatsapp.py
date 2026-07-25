"""WhatsApp channel webhook (AICD §4) — ADDITIVE. Public endpoints (Meta calls them) protected by
the verify-token handshake (GET) and HMAC-SHA256 signature verification (POST). Inbound messages are
dispatched to the WhatsAppChannelService, which reuses the EXACT same AI pipeline as the web app.
An admin-only status endpoint backs the dashboard's connection panel.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from app.api.deps import SessionDep
from app.api.v1.dependencies import require_roles
from app.api.v1.dependencies.services import (
    get_document_intelligence,
    get_document_workspace,
    get_embedding_provider,
    get_provider_router,
)
from app.api.v1.security import Principal
from app.channels.whatsapp import (
    WhatsAppChannelService,
    WhatsAppClient,
    parse,
    verify_challenge,
    verify_signature,
)
from app.config import get_settings
from app.infrastructure.persistence.enums import RoleType
from app.logging import LogChannel, get_logger

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])
_log = get_logger(LogChannel.APPLICATION)
_ADMIN = require_roles(RoleType.ADMINISTRATOR)


@router.get("/webhook", summary="WhatsApp webhook verification (Meta handshake)")
async def verify(
    mode: Annotated[str | None, Query(alias="hub.mode")] = None,
    token: Annotated[str | None, Query(alias="hub.verify_token")] = None,
    challenge: Annotated[str | None, Query(alias="hub.challenge")] = None,
):
    wa = get_settings().whatsapp
    echoed = verify_challenge(mode, token, challenge, wa.verify_token)
    if echoed is None:
        return JSONResponse({"detail": "verification failed"}, status_code=403)
    return PlainTextResponse(echoed)


@router.post("/webhook", summary="WhatsApp inbound message webhook")
async def receive(request: Request, session: SessionDep):
    wa = get_settings().whatsapp
    raw = await request.body()
    sig = request.headers.get("X-Hub-Signature-256")
    if not verify_signature(wa.app_secret, raw, sig):
        _log.warning("whatsapp.invalid_signature", extra={"event": "whatsapp.invalid_signature"})
        return JSONResponse({"detail": "invalid signature"}, status_code=403)

    try:
        payload = await request.json()
    except Exception:  # noqa: BLE001
        return JSONResponse({"detail": "invalid body"}, status_code=400)

    messages = parse(payload)
    if messages:
        svc = WhatsAppChannelService(
            session, provider_router=get_provider_router(),
            embedding_provider=get_embedding_provider(),
            wa_client=WhatsAppClient(wa), doc_workspace=get_document_workspace(),
            doc_intelligence=get_document_intelligence(),
        )
        for m in messages:
            await svc.handle(m)  # never raises out — channel errors are contained
    # Always 200 so Meta does not retry a payload we've accepted.
    return JSONResponse({"status": "ok", "processed": len(messages)})


@router.get("/status", summary="WhatsApp channel status (admin)")
async def status(principal: Annotated[Principal, Depends(_ADMIN)]):
    wa = get_settings().whatsapp

    def mask(v: str | None) -> str | None:
        return None if not v else (v[:4] + "…" if len(v) > 4 else "set")

    return {
        "connection": {"status": "configured" if wa.configured else "not_configured"},
        "webhook": {"verify_token_set": bool(wa.verify_token), "app_secret_set": bool(wa.app_secret)},
        "phone_number": {"id": mask(wa.phone_number_id), "set": bool(wa.phone_number_id)},
        "access_token_set": bool(wa.access_token),
        "api_base_url": wa.api_base_url,
    }
