"""Analytics service — reads ONLY real, already-stored application data (additive; no chat logic
touched). Every metric is computed from the operational tables:

  chat_sessions · messages · citations · audit_logs (chat.interaction payload) · users · chunks/documents

Where a metric has no stored source (provider latency/failovers, uploaded-document analytics,
persisted security counters, feedback), it returns ``None`` / empty so the UI can show an honest
"No data available yet" — nothing is fabricated.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# range key -> a SAFE, fixed SQL predicate on created_at (never interpolates user input)
_RANGES = {
    "today": "created_at >= date_trunc('day', now())",
    "7d": "created_at >= now() - interval '7 days'",
    "30d": "created_at >= now() - interval '30 days'",
    "all": "true",
}


@dataclass
class AnalyticsService:
    session: AsyncSession

    async def _scalar(self, sql: str, **p):
        return (await self.session.execute(text(sql), p)).scalar()

    async def _rows(self, sql: str, **p):
        return (await self.session.execute(text(sql), p)).mappings().all()

    def _pred(self, range_key: str, col: str = "created_at") -> str:
        frag = _RANGES.get(range_key, _RANGES["7d"])
        return frag.replace("created_at", col)

    async def dashboard(self, *, range_key: str = "7d") -> dict:
        m = self._pred(range_key, "m.created_at")
        s = self._pred(range_key, "s.created_at")
        a = self._pred(range_key, "a.created_at")

        # ---------------- 1. OVERVIEW ----------------
        total_convos = await self._scalar(f"SELECT count(*) FROM chat_sessions s WHERE {s}")
        total_msgs = await self._scalar(f"SELECT count(*) FROM messages m WHERE {m}")
        total_users = await self._scalar("SELECT count(*) FROM users WHERE deleted_at IS NULL")
        today_convos = await self._scalar(
            "SELECT count(*) FROM chat_sessions s WHERE s.created_at >= date_trunc('day', now())")
        today_msgs = await self._scalar(
            "SELECT count(*) FROM messages m WHERE m.created_at >= date_trunc('day', now())")
        avg_len = await self._scalar(
            f"SELECT round(count(*)::numeric / NULLIF(count(DISTINCT m.chat_session_id),0), 1) "
            f"FROM messages m WHERE {m}")
        overview = {
            "total_conversations": total_convos or 0,
            "total_messages": total_msgs or 0,
            "total_users": total_users or 0,
            "today_conversations": today_convos or 0,
            "today_messages": today_msgs or 0,
            "avg_conversation_length": float(avg_len) if avg_len is not None else None,
            "avg_response_time_ms": None,  # latency not persisted (provider_usage empty)
        }

        # ---------------- 2. LANGUAGE ----------------
        lang_rows = await self._rows(
            f"SELECT COALESCE(language,'unknown') AS lang, count(*) AS n "
            f"FROM chat_sessions s WHERE {s} GROUP BY 1")
        language = {r["lang"]: r["n"] for r in lang_rows}
        lang_trend = await self._rows(
            f"SELECT to_char(date_trunc('day', s.created_at),'YYYY-MM-DD') AS day, "
            f"COALESCE(language,'unknown') AS lang, count(*) AS n "
            f"FROM chat_sessions s WHERE {s} GROUP BY 1,2 ORDER BY 1")

        # ---------------- 3. CHAT TYPE (from outcome + citations) ----------------
        # KB = answered WITH citations; General AI = answered WITHOUT; plus abstained/refused.
        kb = await self._scalar(
            f"SELECT count(*) FROM messages m WHERE {m} AND m.role='assistant' AND m.outcome='answered' "
            f"AND EXISTS (SELECT 1 FROM citations c WHERE c.message_id=m.id)")
        genai = await self._scalar(
            f"SELECT count(*) FROM messages m WHERE {m} AND m.role='assistant' AND m.outcome='answered' "
            f"AND NOT EXISTS (SELECT 1 FROM citations c WHERE c.message_id=m.id)")
        abstained = await self._scalar(
            f"SELECT count(*) FROM messages m WHERE {m} AND m.role='assistant' AND m.outcome='abstained'")
        refused = await self._scalar(
            f"SELECT count(*) FROM messages m WHERE {m} AND m.role='assistant' AND m.outcome='refused'")
        chat_type = {
            "knowledge_base": kb or 0,
            "general_ai": genai or 0,
            "abstained": abstained or 0,
            "refused": refused or 0,
            "ask_pdf": None,     # document chats are ephemeral (not persisted)
            "combined": None,
        }

        # ---------------- 4. DOCUMENT (not persisted) ----------------
        documents = None  # uploaded docs live in an in-process workspace; nothing stored to query

        # ---------------- 5. PROVIDER (usage from audit payload; failures/latency not stored) ----------------
        prov_rows = await self._rows(
            f"SELECT a.payload->>'provider' AS provider, count(*) AS n FROM audit_logs a "
            f"WHERE {a} AND a.event='chat.interaction' AND a.payload->>'provider' IS NOT NULL "
            f"GROUP BY 1 ORDER BY 2 DESC")
        model_rows = await self._rows(
            f"SELECT a.payload->>'model' AS model, count(*) AS n FROM audit_logs a "
            f"WHERE {a} AND a.event='chat.interaction' AND a.payload->>'model' IS NOT NULL "
            f"GROUP BY 1 ORDER BY 2 DESC")
        provider = {
            "requests_by_provider": {r["provider"]: r["n"] for r in prov_rows},
            "requests_by_model": {r["model"]: r["n"] for r in model_rows},
            "failures": None, "failovers": None, "avg_latency_ms": None,  # not persisted
        }

        # ---------------- 6. KNOWLEDGE BASE ----------------
        avg_cites = await self._scalar(
            f"SELECT round(avg(cc)::numeric,2) FROM ("
            f"  SELECT count(c.id) AS cc FROM messages m LEFT JOIN citations c ON c.message_id=m.id "
            f"  WHERE {m} AND m.role='assistant' AND m.outcome='answered' GROUP BY m.id) t")
        top_sources = await self._rows(
            f"SELECT d.title AS title, count(*) AS n FROM citations c "
            f"JOIN chunks ch ON ch.id=c.chunk_id JOIN documents d ON d.id=ch.document_id "
            f"WHERE {self._pred(range_key,'c.created_at')} GROUP BY d.title ORDER BY 2 DESC LIMIT 10")
        top_questions = await self._rows(
            f"SELECT a.payload->>'question' AS q, count(*) AS n FROM audit_logs a "
            f"WHERE {a} AND a.event='chat.interaction' AND a.payload->>'question' IS NOT NULL "
            f"GROUP BY 1 ORDER BY 2 DESC LIMIT 10")
        kb_analytics = {
            "avg_citation_count": float(avg_cites) if avg_cites is not None else None,
            "grounded_responses": kb or 0,
            "general_ai_responses": genai or 0,
            "abstained_responses": abstained or 0,
            "rejected_responses": refused or 0,
            "most_used_sources": [{"title": r["title"], "count": r["n"]} for r in top_sources],
            "most_asked": [{"question": r["q"], "count": r["n"]} for r in top_questions],
        }

        # ---------------- 7. SECURITY (not persisted to the analytics store) ----------------
        security = None  # injection/guard events are logged but not stored as queryable rows

        # ---------------- 8. USER ACTIVITY ----------------
        dau = await self._scalar(
            "SELECT count(DISTINCT user_id) FROM chat_sessions "
            "WHERE created_at >= date_trunc('day', now()) AND user_id IS NOT NULL")
        wau = await self._scalar(
            "SELECT count(DISTINCT user_id) FROM chat_sessions "
            "WHERE created_at >= now() - interval '7 days' AND user_id IS NOT NULL")
        avg_chats_user = await self._scalar(
            f"SELECT round(count(*)::numeric / NULLIF(count(DISTINCT user_id),0),1) "
            f"FROM chat_sessions s WHERE {s} AND user_id IS NOT NULL")
        avg_msgs_user = await self._scalar(
            f"SELECT round(count(m.*)::numeric / NULLIF(count(DISTINCT s.user_id),0),1) "
            f"FROM messages m JOIN chat_sessions s ON s.id=m.chat_session_id "
            f"WHERE {self._pred(range_key,'m.created_at')} AND s.user_id IS NOT NULL")
        user_activity = {
            "daily_active_users": dau or 0,
            "weekly_active_users": wau or 0,
            "avg_chats_per_user": float(avg_chats_user) if avg_chats_user is not None else None,
            "avg_messages_per_user": float(avg_msgs_user) if avg_msgs_user is not None else None,
        }

        # ---------------- 9. PERFORMANCE (latency not persisted) ----------------
        performance = None

        # ---------------- CHANNEL DISTRIBUTION (Phase 7: web / whatsapp / …) ----------------
        conv_ch = await self._rows(
            f"SELECT COALESCE(channel::text,'web') AS ch, count(*) AS n FROM chat_sessions s "
            f"WHERE {s} GROUP BY 1")
        msg_ch = await self._rows(
            f"SELECT COALESCE(cs.channel::text,'web') AS ch, count(*) AS n FROM messages m "
            f"JOIN chat_sessions cs ON cs.id=m.chat_session_id WHERE {m} GROUP BY 1")
        channels = {
            "conversations_by_channel": {r["ch"]: r["n"] for r in conv_ch},
            "messages_by_channel": {r["ch"]: r["n"] for r in msg_ch},
        }

        # ---------------- LMS (Phase 8) — real config + engagement (empty until connected) ----------------
        from app.config import get_settings

        lms_provider = get_settings().lms_provider
        lms_events = await self._rows(
            f"SELECT a.event AS ev, count(*) AS n FROM audit_logs a WHERE {a} "
            f"AND a.event LIKE 'lms.%' GROUP BY 1")
        lms = {
            "provider": lms_provider,
            "connected": lms_provider != "null",
            "engagement": {r["ev"]: r["n"] for r in lms_events},  # empty until an LMS is wired + used
        }

        return {
            "channels": channels,
            "lms": lms,
            "range": range_key,
            "overview": overview,
            "language": {"counts": language, "trend": [dict(r) for r in lang_trend]},
            "chat_type": chat_type,
            "documents": documents,
            "provider": provider,
            "knowledge_base": kb_analytics,
            "security": security,
            "user_activity": user_activity,
            "performance": performance,
        }
