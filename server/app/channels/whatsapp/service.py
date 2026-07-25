"""WhatsApp channel service — a THIN adapter, not a second chatbot.

Inbound text is routed through the EXACT same components the web app uses:
  * KB questions  → ``build_orchestrator(...).answer(...)`` (Hybrid RAG, Runtime Guard, grounding,
    citations, provider failover — unchanged);
  * questions after a PDF upload → ``DocumentIntelligence.answer(...)`` (the Ask-PDF engine).
Conversations are persisted with ``channel=whatsapp`` (so Phase-6 analytics counts them by channel)
using the existing ``ChatRepository``. No AI/persistence logic is duplicated here.
"""

from __future__ import annotations

import uuid

from sqlalchemy import text as _sql
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.contracts import AnswerRequest
from app.ai.orchestrator import build_orchestrator
from app.channels.whatsapp.client import WhatsAppClient, WhatsAppNotConfigured
from app.channels.whatsapp.contracts import IncomingMessage, WaMessageType
from app.channels.whatsapp.formatter import format_answer, unsupported_reply
from app.config import get_settings
from app.infrastructure.persistence.enums import (
    AnswerOutcome,
    ChannelType,
    MessageRole,
    RoleType,
)
from app.infrastructure.persistence.models import Citation, Message
from app.infrastructure.persistence.repositories.chat import ChatRepository
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)
_WA_NS = uuid.UUID("6f0d8e2a-1b3c-4d5e-8f90-a1b2c3d4e5f6")  # stable namespace for phone→user_id


def _role() -> RoleType:
    try:
        return RoleType(get_settings().whatsapp.default_role)
    except Exception:  # noqa: BLE001
        return RoleType.TRAINER


class WhatsAppChannelService:
    def __init__(self, session: AsyncSession, *, provider_router, embedding_provider,
                 wa_client: WhatsAppClient, doc_workspace=None, doc_intelligence=None):
        self._s = session
        self._router = provider_router
        self._embed = embedding_provider
        self._wa = wa_client
        self._ws = doc_workspace
        self._di = doc_intelligence
        self._chat = ChatRepository(session)

    # ---------------- entry ----------------
    async def handle(self, msg: IncomingMessage) -> None:
        try:
            if msg.type in (WaMessageType.TEXT, WaMessageType.INTERACTIVE) and (msg.text or "").strip():
                await self._handle_text(msg)
            elif msg.type == WaMessageType.DOCUMENT:
                await self._handle_document(msg)
            else:
                await self._safe_reply(msg.wa_from, unsupported_reply(msg.raw_type or msg.type.value))
        except WhatsAppNotConfigured:
            _log.warning("whatsapp.send_skipped_no_credentials",
                         extra={"event": "whatsapp.send_skipped_no_credentials"})
        except Exception:  # noqa: BLE001 - a channel error must never crash the webhook
            _log.error("whatsapp.handle_failed", extra={"event": "whatsapp.handle_failed"})

    # ---------------- text (reuses the AI pipeline) ----------------
    async def _handle_text(self, msg: IncomingMessage) -> None:
        user_id = uuid.uuid5(_WA_NS, f"whatsapp:{msg.wa_from}")
        await self._ensure_user(user_id, msg.wa_from, msg.contact_name)
        conv = await self._conversation(user_id)
        session_key = f"whatsapp:{msg.wa_from}"

        has_docs = bool(self._ws and self._di and self._ws.list_documents(session_key))
        if has_docs:  # Ask-PDF path (reuses DocumentIntelligence)
            ans = await self._di.answer(session_key, msg.text, language="en")
            answer_text, outcome_answered = ans.answer, not ans.abstained
            titles = [c.doc_name for c in ans.citations]
            citations, confidence, kb_version_id, language = [], ans.confidence, None, ans.language
        else:  # Knowledge-Base path (reuses the orchestrator — the same pipeline as web)
            orch = build_orchestrator(self._s, provider_router=self._router, embedding_provider=self._embed)
            r = await orch.answer(AnswerRequest(query=msg.text, role=_role(), user_id=user_id,
                                                session_id=conv.id, language=None))
            answer_text = r.answer
            outcome_answered = r.outcome is AnswerOutcome.ANSWERED
            citations, confidence, kb_version_id, language = r.citations, r.confidence, r.kb_version_id, r.language
            titles = await self._titles([c.document_id for c in citations])

        await self._persist(conv.id, msg.text, answer_text, language,
                            outcome_answered, confidence, kb_version_id, citations)
        reply = format_answer(answer_text, titles, abstained=not outcome_answered)
        await self._safe_reply(msg.wa_from, reply)

    # ---------------- document (reuses Ask-PDF ingestion) ----------------
    async def _handle_document(self, msg: IncomingMessage) -> None:
        if not (msg.media_mime or "").lower().startswith(("application/pdf", "application/vnd", "text/")):
            await self._safe_reply(msg.wa_from, unsupported_reply(msg.media_mime or "document"))
            return
        if not (self._ws and msg.media_id):
            await self._safe_reply(msg.wa_from,
                                   "Document uploads over WhatsApp aren't available right now.")
            return
        data, _mime = await self._wa.download_media(msg.media_id)  # needs live credentials
        parsed = await self._ws.add_document(f"whatsapp:{msg.wa_from}", msg.filename or "document.pdf", data)
        await self._safe_reply(
            msg.wa_from,
            f"📄 Got '{parsed.name}' ({parsed.page_count} pages). Ask me a question about it.",
        )

    # ---------------- helpers ----------------
    async def _ensure_user(self, user_id: uuid.UUID, phone: str, name: str | None) -> None:
        """Idempotently create a WhatsApp-channel user so chat_sessions.user_id FK is satisfied.
        Additive — a distinct WhatsApp identity; the web user table/logic is unchanged."""
        await self._s.execute(_sql(
            "INSERT INTO users (id, email, external_subject, display_name, is_active) "
            "VALUES (:id, :email, :sub, :name, true) ON CONFLICT (id) DO NOTHING"),
            {"id": user_id, "email": f"whatsapp-{phone}@channel.local",
             "sub": f"whatsapp:{phone}", "name": name or f"WhatsApp {phone}"})
        await self._s.flush()

    async def _conversation(self, user_id: uuid.UUID):
        row = (await self._s.execute(_sql(
            "SELECT id FROM chat_sessions WHERE user_id=:u AND channel='whatsapp' "
            "AND deleted_at IS NULL ORDER BY created_at DESC LIMIT 1"), {"u": user_id})).first()
        if row:
            from app.infrastructure.persistence.models import ChatSession

            return await self._s.get(ChatSession, row[0])
        return await self._chat.create_conversation(user_id=user_id, language=None,
                                                    channel=ChannelType.WHATSAPP)

    async def _titles(self, document_ids) -> list[str]:
        ids = [d for d in document_ids if d]
        if not ids:
            return []
        rows = (await self._s.execute(
            _sql("SELECT DISTINCT title FROM documents WHERE id = ANY(:ids)"), {"ids": ids})).all()
        return [r[0] for r in rows if r[0]]

    async def _persist(self, conv_id, question, answer, language, answered, confidence,
                       kb_version_id, citations) -> None:
        seq = await self._chat.next_sequence(conv_id)
        self._chat.add_message(Message(chat_session_id=conv_id, sequence=seq, role=MessageRole.USER,
                                       content=question, language=language))
        assistant = self._chat.add_message(Message(
            chat_session_id=conv_id, sequence=seq + 1, role=MessageRole.ASSISTANT, content=answer,
            language=language, outcome=(AnswerOutcome.ANSWERED if answered else AnswerOutcome.ABSTAINED),
            confidence=confidence, kb_version_id=kb_version_id))
        await self._s.flush()
        if citations:
            self._chat.add_citations([
                Citation(message_id=assistant.id, chunk_id=c.chunk_id,
                         kb_version_id=c.kb_version_id, rank=getattr(c, "rank", None))
                for c in citations
            ])
        await self._s.commit()

    async def _safe_reply(self, to: str, body: str) -> None:
        await self._wa.send_text(to, body)
