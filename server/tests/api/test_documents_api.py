"""Document Intelligence API — live integration tests (hit the running server over HTTP).

Exercises upload → list → chat (grounded+cited) → summarize → delete, plus security: auth required,
size/format rejection, cross-session isolation, and 404 on foreign/absent docs. Requires the stack
up (server :8000, Ollama bge-m3, a healthy generation target).
"""

from __future__ import annotations

import httpx
import pytest

BASE = "http://localhost:8000/api/v1"
TRAINER = {"email": "trainer@skills4future.local", "password": "Trainer123!"}
STUDENT = {"email": "student@skills4future.local", "password": "Student123!"}

NOVA = (
    b"Project Nova - Quarterly Report. Revenue for Q3 was 4.2 million dollars, up 18 percent. "
    b"The project lead is Priya Sharma. The deadline is 15 December."
)


async def _token(c: httpx.AsyncClient, creds: dict) -> str:
    r = await c.post(f"{BASE}/auth/login", json=creds)
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_upload_list_chat_summarize_delete():
    async with httpx.AsyncClient(timeout=90) as c:
        h = {"Authorization": f"Bearer {await _token(c, TRAINER)}"}

        # upload
        r = await c.post(f"{BASE}/document-workspace/upload", headers=h,
                         files={"file": ("nova.txt", NOVA, "text/plain")})
        assert r.status_code == 200, r.text
        doc = r.json()
        assert doc["chunks"] >= 1 and doc["pages"] >= 1 and doc["status"] == "ready"
        did = doc["document_id"]

        # list shows it
        r = await c.get(f"{BASE}/document-workspace", headers=h)
        assert r.status_code == 200
        assert any(d["document_id"] == did for d in r.json()["documents"])

        # grounded, cited chat
        r = await c.post(f"{BASE}/document-workspace/chat", headers=h,
                         json={"question": "What was the Q3 revenue?", "document_ids": [did], "language": "en"})
        assert r.status_code == 200, r.text
        a = r.json()
        assert a["source"] == "uploaded_document" and a["grounded"] is True
        assert len(a["citations"]) >= 1 and a["citations"][0]["doc_name"] == "nova.txt"
        assert ("4.2" in a["answer"]) or ("18" in a["answer"])

        # summarize
        r = await c.post(f"{BASE}/document-workspace/summarize", headers=h,
                         json={"document_ids": [did], "style": "executive"})
        assert r.status_code == 200, r.text
        assert r.json()["source"] == "uploaded_document"

        # delete → 204, then 404
        assert (await c.delete(f"{BASE}/document-workspace/{did}", headers=h)).status_code == 204
        assert (await c.delete(f"{BASE}/document-workspace/{did}", headers=h)).status_code == 404


@pytest.mark.asyncio
async def test_security_auth_size_format():
    async with httpx.AsyncClient(timeout=60) as c:
        # unauthenticated → 401/403
        assert (await c.get(f"{BASE}/document-workspace")).status_code in (401, 403)

        h = {"Authorization": f"Bearer {await _token(c, TRAINER)}"}
        # unsupported format → 415
        r = await c.post(f"{BASE}/document-workspace/upload", headers=h,
                         files={"file": ("virus.exe", b"MZ\x90\x00", "application/octet-stream")})
        assert r.status_code == 415, r.text
        # empty file → 400
        r = await c.post(f"{BASE}/document-workspace/upload", headers=h,
                         files={"file": ("empty.txt", b"", "text/plain")})
        assert r.status_code == 400


@pytest.mark.asyncio
async def test_cross_session_isolation():
    async with httpx.AsyncClient(timeout=90) as c:
        ht = {"Authorization": f"Bearer {await _token(c, TRAINER)}"}
        try:
            hs = {"Authorization": f"Bearer {await _token(c, STUDENT)}"}
        except AssertionError:
            pytest.skip("student account not seeded in this environment")

        r = await c.post(f"{BASE}/document-workspace/upload", headers=ht,
                         files={"file": ("secret.txt", b"The launch code is ORION-9.", "text/plain")})
        assert r.status_code == 200
        tdoc = r.json()["document_id"]

        # the student session must NOT see the trainer's document
        r = await c.get(f"{BASE}/document-workspace", headers=hs)
        assert all(d["document_id"] != tdoc for d in r.json()["documents"])
        # and cannot delete it (not in their session → 404)
        assert (await c.delete(f"{BASE}/document-workspace/{tdoc}", headers=hs)).status_code == 404

        await c.delete(f"{BASE}/document-workspace/{tdoc}", headers=ht)
