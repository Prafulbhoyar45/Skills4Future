"""Outbound WhatsApp Business Cloud API client (text send + media download) with bounded retry on
transient failures (429 / 5xx / timeout). Requires live credentials; without them it refuses to
send (raising WhatsAppNotConfigured) rather than pretending to succeed."""
from __future__ import annotations

import asyncio

import httpx

from app.config.settings import WhatsAppSettings
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.APPLICATION)


class WhatsAppNotConfigured(RuntimeError):
    """Raised when send/download is attempted without full credentials."""


class WhatsAppSendError(RuntimeError):
    pass


class WhatsAppClient:
    def __init__(self, settings: WhatsAppSettings, *, max_retries: int = 3):
        self._s = settings
        self._max_retries = max_retries

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._s.access_token}", "Content-Type": "application/json"}

    async def send_text(self, to: str, body: str) -> dict:
        if not self._s.configured:
            raise WhatsAppNotConfigured("WhatsApp credentials are not set")
        url = f"{self._s.api_base_url}/{self._s.phone_number_id}/messages"
        payload = {"messaging_product": "whatsapp", "recipient_type": "individual",
                   "to": to, "type": "text", "text": {"preview_url": False, "body": body}}
        return await self._post_with_retry(url, payload)

    async def _post_with_retry(self, url: str, payload: dict) -> dict:
        last: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                async with httpx.AsyncClient(timeout=20) as cl:
                    r = await cl.post(url, headers=self._headers(), json=payload)
                if r.status_code == 200:
                    return r.json()
                if r.status_code in (429, 500, 502, 503, 504):
                    last = WhatsAppSendError(f"transient {r.status_code}")
                else:
                    raise WhatsAppSendError(f"send failed {r.status_code}: {r.text[:160]}")
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last = exc
            await asyncio.sleep(0.5 * (2 ** attempt))
        raise WhatsAppSendError(f"send exhausted retries: {last}")

    async def download_media(self, media_id: str) -> tuple[bytes, str]:
        if not self._s.configured:
            raise WhatsAppNotConfigured("WhatsApp credentials are not set")
        async with httpx.AsyncClient(timeout=30) as cl:
            meta = (await cl.get(f"{self._s.api_base_url}/{media_id}", headers=self._headers())).json()
            url, mime = meta.get("url"), meta.get("mime_type", "application/octet-stream")
            data = (await cl.get(url, headers={"Authorization": f"Bearer {self._s.access_token}"})).content
        return data, mime
