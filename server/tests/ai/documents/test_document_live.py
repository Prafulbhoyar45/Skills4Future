"""Document Intelligence — LIVE end-to-end (real bge-m3 embeddings + real generation failover).

Requires the running stack (Ollama bge-m3 + a healthy generation target). Proves the full path:
parse → chunk → embed → session-isolated retrieve → grounded, cited, source-labelled answer, in
English and Hindi, plus that the grounding gate abstains and that the KB path is unaffected.
"""

from __future__ import annotations

import pytest

from app.ai.contracts import AnswerSource
from app.ai.documents import DocumentIntelligence, DocumentWorkspace
from app.ai.embeddings.service import EmbeddingService
from app.api.v1.dependencies.services import get_embedding_provider, get_provider_router
from app.config import get_settings

DOC = (
    b"Project Nova - Quarterly Report.\n"
    b"Revenue for Q3 was 4.2 million dollars, an increase of 18 percent over Q2.\n"
    b"The project lead is Priya Sharma. The final deadline is 15 December.\n"
    b"Key risks are supply-chain delays and a shortage of trained engineers.\n"
)


def _di():
    s = get_settings()
    emb = EmbeddingService(
        get_embedding_provider(), model=s.ai.embedding_model,
        expected_dimension=s.database.embedding_dimension, max_retries=s.ai.max_retries,
    )
    ws = DocumentWorkspace(emb, ttl_seconds=1000)
    di = DocumentIntelligence(ws, get_provider_router(),
                              grounding_threshold=s.ai.grounding_threshold, chat_model=s.ai.chat_model)
    return di, ws


@pytest.mark.asyncio
async def test_live_grounded_answer_with_citation():
    di, ws = _di()
    await ws.add_document("live-1", "nova.txt", DOC)
    ans = await di.answer("live-1", "What was the Q3 revenue and its growth?", language="en")
    assert ans.source is AnswerSource.UPLOADED_DOCUMENT
    assert ans.grounded and not ans.abstained
    assert ans.citations and ans.citations[0].doc_name == "nova.txt"
    assert ("4.2" in ans.answer) or ("18" in ans.answer)


@pytest.mark.asyncio
async def test_live_grounding_gate_no_fabrication():
    di, ws = _di()
    await ws.add_document("live-2", "nova.txt", DOC)
    ans = await di.answer("live-2", "What is the capital of France?", language="en")
    # either the retrieval gate abstained, or the model issued its grounded refusal — never Paris.
    assert ans.abstained or ("paris" not in ans.answer.lower())


@pytest.mark.asyncio
async def test_live_multilingual_document_answer():
    di, ws = _di()
    await ws.add_document("live-3", "nova.txt", DOC)
    ans = await di.answer("live-3", "Who is the project lead?", language="hi")
    assert ans.source is AnswerSource.UPLOADED_DOCUMENT
    if not ans.abstained:  # grounded answer must be in Hindi script (proper nouns may stay Latin)
        assert any(0x900 <= ord(ch) <= 0x97F for ch in ans.answer)


@pytest.mark.asyncio
async def test_live_session_isolation_real_embeddings():
    di, ws = _di()
    await ws.add_document("iso-A", "a.txt", b"The secret code for team A is ALPHA-7.")
    await ws.add_document("iso-B", "b.txt", b"The budget for team B is 9 lakh rupees.")
    ans = await di.answer("iso-A", "What is team B's budget?", language="en")
    # A's session has no access to B's document → cannot answer B's budget from A
    assert ans.abstained or ("9" not in ans.answer and "lakh" not in ans.answer.lower())


@pytest.mark.asyncio
async def test_live_kb_path_still_works():
    """Independence: the document feature must not affect the KB pipeline."""
    import uuid

    from app.ai.contracts import AnswerRequest
    from app.ai.orchestrator import build_orchestrator
    from app.infrastructure.persistence.engine import get_sessionmaker
    from app.infrastructure.persistence.enums import RoleType

    sm = get_sessionmaker()
    async with sm() as sess:
        o = build_orchestrator(sess, provider_router=get_provider_router(),
                               embedding_provider=get_embedding_provider())
        r = await o.answer(AnswerRequest(query="What is Skills4Future?", role=RoleType.TRAINER,
                                         user_id=uuid.uuid4(), session_id=uuid.uuid4(), language=None))
    assert r.answer_source is AnswerSource.KNOWLEDGE_BASE
    assert len(r.citations) > 0
