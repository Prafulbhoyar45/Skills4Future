"""Parse a WhatsApp Business Cloud webhook payload into normalized IncomingMessages. Status/receipt
events and unknown shapes are ignored (returns []) — never crashes on unexpected input."""
from __future__ import annotations

from app.channels.whatsapp.contracts import IncomingMessage, WaMessageType

_SUPPORTED = {"text", "interactive", "document", "image", "audio", "location"}


def parse(payload: dict) -> list[IncomingMessage]:
    out: list[IncomingMessage] = []
    if not isinstance(payload, dict):
        return out
    for entry in payload.get("entry", []) or []:
        for change in entry.get("changes", []) or []:
            value = change.get("value", {}) or {}
            names = {c.get("wa_id"): (c.get("profile", {}) or {}).get("name")
                     for c in value.get("contacts", []) or []}
            for m in value.get("messages", []) or []:  # 'statuses' (delivery receipts) are skipped
                out.append(_one(m, names))
    return out


def _one(m: dict, names: dict) -> IncomingMessage:
    wa_from = m.get("from", "")
    mid = m.get("id", "")
    mtype = m.get("type", "")
    base = dict(wa_from=wa_from, wa_message_id=mid, raw_type=mtype,
                contact_name=names.get(wa_from), _raw=m)
    if mtype == "text":
        return IncomingMessage(type=WaMessageType.TEXT, text=(m.get("text", {}) or {}).get("body", ""), **base)
    if mtype == "interactive":
        it = m.get("interactive", {}) or {}
        reply = it.get("button_reply") or it.get("list_reply") or {}
        return IncomingMessage(type=WaMessageType.INTERACTIVE,
                               text=reply.get("title") or reply.get("id") or "", **base)
    if mtype == "document":
        d = m.get("document", {}) or {}
        return IncomingMessage(type=WaMessageType.DOCUMENT, media_id=d.get("id"),
                               media_mime=d.get("mime_type"), filename=d.get("filename", "document"), **base)
    if mtype in ("image", "audio"):
        d = m.get(mtype, {}) or {}
        return IncomingMessage(type=WaMessageType(mtype), media_id=d.get("id"),
                               media_mime=d.get("mime_type"), **base)
    if mtype == "location":
        return IncomingMessage(type=WaMessageType.LOCATION, **base)
    return IncomingMessage(type=WaMessageType.UNSUPPORTED, **base)
