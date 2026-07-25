"""Admin Analytics API — live integration tests. Verifies role-based access (admin-only), that
metrics come from real stored data, and that unstored sections return honest nulls (empty state).
"""

from __future__ import annotations

import httpx
import pytest

BASE = "http://localhost:8000/api/v1"
ADMIN = {"email": "admin@skills4future.local", "password": "Admin123!"}
TRAINER = {"email": "trainer@skills4future.local", "password": "Trainer123!"}


async def _token(c, creds):
    r = await c.post(f"{BASE}/auth/login", json=creds)
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_analytics_requires_admin():
    async with httpx.AsyncClient(timeout=60) as c:
        # unauthenticated
        assert (await c.get(f"{BASE}/analytics/dashboard")).status_code in (401, 403)
        # trainer forbidden
        ht = {"Authorization": f"Bearer {await _token(c, TRAINER)}"}
        assert (await c.get(f"{BASE}/analytics/dashboard", headers=ht)).status_code == 403
        assert (await c.get(f"{BASE}/analytics/health", headers=ht)).status_code == 403


@pytest.mark.asyncio
async def test_analytics_dashboard_real_data_and_empty_states():
    async with httpx.AsyncClient(timeout=60) as c:
        h = {"Authorization": f"Bearer {await _token(c, ADMIN)}"}
        r = await c.get(f"{BASE}/analytics/dashboard?range=all", headers=h)
        assert r.status_code == 200, r.text
        d = r.json()
        # real, stored metrics
        ov = d["overview"]
        assert isinstance(ov["total_conversations"], int)
        assert isinstance(ov["total_messages"], int)
        assert ov["total_users"] >= 1
        assert isinstance(d["language"]["counts"], dict)
        assert "knowledge_base" in d["chat_type"]
        assert d["knowledge_base"]["grounded_responses"] >= 0
        # honest empty states for unstored data
        assert d["overview"]["avg_response_time_ms"] is None
        assert d["documents"] is None
        assert d["security"] is None
        assert d["performance"] is None
        assert d["chat_type"]["ask_pdf"] is None  # ephemeral, not persisted

    # range filter accepted
    async with httpx.AsyncClient(timeout=60) as c:
        h = {"Authorization": f"Bearer {await _token(c, ADMIN)}"}
        for rng in ("today", "7d", "30d", "all"):
            assert (await c.get(f"{BASE}/analytics/dashboard?range={rng}", headers=h)).status_code == 200
        # invalid range rejected by validation
        assert (await c.get(f"{BASE}/analytics/dashboard?range=bogus", headers=h)).status_code == 422


@pytest.mark.asyncio
async def test_analytics_health_live_probes():
    async with httpx.AsyncClient(timeout=60) as c:
        h = {"Authorization": f"Bearer {await _token(c, ADMIN)}"}
        r = await c.get(f"{BASE}/analytics/health", headers=h)
        assert r.status_code == 200, r.text
        health = r.json()
        assert health["backend"]["status"] == "ok"
        assert health["database"]["status"] == "ok"
        assert health["knowledge_base"]["status"] in ("ok", "no_active_version")
        assert "chat_model" in health["llm_provider"]
