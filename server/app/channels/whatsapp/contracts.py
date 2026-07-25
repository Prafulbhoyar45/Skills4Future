"""Normalized inbound WhatsApp message (provider-independent)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class WaMessageType(str, Enum):
    TEXT = "text"
    INTERACTIVE = "interactive"   # button / list reply
    DOCUMENT = "document"
    IMAGE = "image"
    AUDIO = "audio"
    LOCATION = "location"
    UNSUPPORTED = "unsupported"


@dataclass
class IncomingMessage:
    wa_from: str                      # sender wa_id (phone) — treated as PII, never returned to clients
    wa_message_id: str
    type: WaMessageType
    text: str | None = None           # text body OR interactive reply text
    media_id: str | None = None
    media_mime: str | None = None
    filename: str | None = None
    contact_name: str | None = None
    raw_type: str | None = None       # original WhatsApp type string (for logging unsupported)
    _raw: dict = field(default_factory=dict, repr=False)
