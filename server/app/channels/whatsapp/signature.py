"""Webhook verification: GET challenge (verify token) + POST signature (HMAC-SHA256 with app secret).
No request is trusted without a valid signature — Meta signs every payload with the app secret."""
from __future__ import annotations

import hashlib
import hmac


def verify_challenge(mode: str | None, token: str | None, challenge: str | None,
                     expected_verify_token: str | None) -> str | None:
    """Return the challenge to echo iff Meta's subscription handshake is valid, else None."""
    if not expected_verify_token:
        return None
    if mode == "subscribe" and token and hmac.compare_digest(token, expected_verify_token):
        return challenge
    return None


def verify_signature(app_secret: str | None, raw_body: bytes, header: str | None) -> bool:
    """Constant-time verify of the ``X-Hub-Signature-256: sha256=<hex>`` header over the raw body."""
    if not app_secret or not header:
        return False
    if not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.split("=", 1)[1])
