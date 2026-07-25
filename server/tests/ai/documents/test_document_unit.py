"""Document Intelligence — hermetic unit tests (no external services).

Uses a deterministic keyword embedder + a scripted router so parsing, chunking, session isolation,
the grounding gate, citation extraction, source labelling, and combined-source labelling are all
tested without Ollama/Groq. Live end-to-end proof (real bge-m3 + real generation) is in
test_document_live.py.
"""

from __future__ import annotations

import uuid
import zlib

import pytest

from app.ai.contracts import AnswerSource, Completion
from app.ai.documents.contracts import DocumentFormat, UnsupportedDocumentError
from app.ai.documents.parser import detect_format, parse
from app.ai.documents.qa import DocumentIntelligence
from app.ai.documents.workspace import DocumentWorkspace
from app.ai.providers.registry import ProviderUnavailableError

# ---------------------------------------------------------------- fakes
_VOCAB = ["partners", "shell", "edunet", "internship", "eligibility", "certificate",
          "python", "budget", "revenue", "safety", "timeline", "quantum"]


class _KeywordEmbedder:
    """Deterministic bag-of-words vectors so cosine similarity is meaningful and testable."""

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            low = t.lower()
            out.append([float(low.count(w)) + 0.01 for w in _VOCAB])
        return out


class _ScriptedRouter:
    def __init__(self, text="Answer grounded in [source 0].", fail=False):
        self._text = text
        self._fail = fail
        self.last_prompt = None
        self.last_system = None

    async def generate(self, prompt, params):
        self.last_prompt = prompt
        self.last_system = params.system
        if self._fail:
            raise ProviderUnavailableError("all targets down")
        return Completion(text=self._text, provider="grok", model=params.model)


def _di(router=None, embedder=None, ws=None):
    ws = ws or DocumentWorkspace(embedder or _KeywordEmbedder(), ttl_seconds=1000, clock=lambda: 0.0)
    di = DocumentIntelligence(ws, router or _ScriptedRouter(), grounding_threshold=0.35,
                              chat_model="test-model")
    return di, ws


def _make_pdf(pages_text: list[str]) -> bytes:
    """Build a minimal but valid multi-page PDF with extractable text (no external lib)."""
    objs: list[bytes] = []

    def content_stream(text: str) -> bytes:
        safe = text.replace("\\", "").replace("(", "").replace(")", "")
        body = f"BT /F1 12 Tf 72 720 Td ({safe}) Tj ET".encode()
        return b"<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body)

    n_pages = len(pages_text)
    # object numbering: 1=catalog 2=pages 3..=page objs, then content objs, then font
    page_ids = list(range(3, 3 + n_pages))
    content_ids = list(range(3 + n_pages, 3 + 2 * n_pages))
    font_id = 3 + 2 * n_pages
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>".encode())
    for pid, cid in zip(page_ids, content_ids):
        objs.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                     f"/Contents {cid} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>").encode())
    for text in pages_text:
        objs.append(content_stream(text))
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF".encode()
    return bytes(out)


# ---------------------------------------------------------------- parser
def test_detect_format():
    assert detect_format("a.pdf") is DocumentFormat.PDF
    assert detect_format("a.DOCX") is DocumentFormat.DOCX
    assert detect_format("notes.md") is DocumentFormat.MARKDOWN
    with pytest.raises(UnsupportedDocumentError):
        detect_format("a.exe")


def test_parse_txt():
    doc = parse("n.txt", b"Skills4Future partners are Shell and Edunet.")
    assert doc.fmt is DocumentFormat.TXT
    assert doc.page_count == 1
    assert "Shell" in doc.pages[0].text


def test_parse_markdown_sections():
    md = b"# Intro\nHello.\n## Partners\nShell and Edunet.\n"
    doc = parse("n.md", md)
    sections = [p.section for p in doc.pages]
    assert "Intro" in sections and "Partners" in sections


def test_parse_pdf_pages():
    pdf = _make_pdf(["First page about partners Shell", "Second page about eligibility"])
    doc = parse("r.pdf", pdf)
    assert doc.fmt is DocumentFormat.PDF
    assert doc.page_count == 2
    assert doc.pages[0].page_no == 1
    assert "partners" in doc.pages[0].text.lower()
    assert not doc.scanned_image_only


def test_scanned_pdf_detected():
    # a PDF page with no text content stream => no extractable text => OCR boundary flagged
    pdf = _make_pdf([""])
    doc = parse("scan.pdf", pdf)
    assert doc.scanned_image_only is True


# ---------------------------------------------------------------- workspace: isolation & admin
@pytest.mark.asyncio
async def test_session_isolation():
    _, ws = _di()
    await ws.add_document("session-A", "a.txt", b"partners shell edunet")
    await ws.add_document("session-B", "b.txt", b"budget revenue timeline")
    assert len(ws.list_documents("session-A")) == 1
    assert len(ws.list_documents("session-B")) == 1
    # A cannot retrieve B's content and vice-versa
    a_hits = await ws.retrieve("session-A", "budget revenue")
    assert all("budget" not in h.chunk.text for h in a_hits) or a_hits == []
    assert ws.list_documents("session-C") == []  # unknown session sees nothing


@pytest.mark.asyncio
async def test_add_list_delete():
    _, ws = _di()
    doc = await ws.add_document("s", "doc.txt", b"python internship eligibility")
    listing = ws.list_documents("s")
    assert listing[0]["name"] == "doc.txt" and listing[0]["chunks"] >= 1
    assert ws.delete_document("s", doc.doc_id) is True
    assert ws.list_documents("s") == []


@pytest.mark.asyncio
async def test_cleanup_ttl():
    clock = {"t": 0.0}
    ws = DocumentWorkspace(_KeywordEmbedder(), ttl_seconds=10.0, clock=lambda: clock["t"])
    await ws.add_document("s", "d.txt", b"partners shell")
    clock["t"] = 100.0  # exceed TTL
    assert ws.list_documents("s") == []  # swept


@pytest.mark.asyncio
async def test_retrieval_ranks_relevant_chunk_first():
    _, ws = _di()
    await ws.add_document("s", "d.txt",
                          b"Section one: the partners are Shell and Edunet.\n\n"
                          b"Section two: the internship eligibility requires a laptop.")
    hits = await ws.retrieve("s", "who are the partners")
    assert hits and "partners" in hits[0].chunk.text.lower()


# ---------------------------------------------------------------- QA: grounding, citations, labels
@pytest.mark.asyncio
async def test_qa_grounded_answer_has_document_citation():
    di, ws = _di(router=_ScriptedRouter("The partners are Shell and Edunet [source 0]."))
    await ws.add_document("s", "brief.txt", b"The partners are Shell India and Edunet Foundation.")
    ans = await di.answer("s", "who are the partners", language="en")
    assert ans.source is AnswerSource.UPLOADED_DOCUMENT
    assert ans.grounded and not ans.abstained
    assert ans.citations and ans.citations[0].doc_name == "brief.txt"
    assert ans.citations[0].chunk_ref.startswith("doc:brief.txt")


@pytest.mark.asyncio
async def test_qa_grounding_gate_abstains_when_irrelevant():
    di, ws = _di()
    await ws.add_document("s", "brief.txt", b"partners shell edunet")
    # a query with zero keyword overlap scores below threshold -> abstain, never fabricate
    ans = await di.answer("s", "quantum entanglement", language="en")
    assert ans.abstained and not ans.grounded
    assert ans.abstention_reason == "no_context"
    assert ans.citations == []


@pytest.mark.asyncio
async def test_qa_provider_unavailable_is_service_message_not_doc_gap():
    di, ws = _di(router=_ScriptedRouter(fail=True))
    await ws.add_document("s", "brief.txt", b"partners shell edunet")
    ans = await di.answer("s", "who are the partners", language="en")
    assert ans.abstained and ans.abstention_reason == "provider_unavailable"
    assert "service issue" in ans.answer.lower()
    assert "not a problem with your document" in ans.answer.lower()


@pytest.mark.asyncio
async def test_qa_honours_response_language_directive():
    router = _ScriptedRouter("उत्तर [source 0].")
    di, ws = _di(router=router)
    await ws.add_document("s", "brief.txt", b"partners shell edunet internship")
    await di.answer("s", "partners", language="hi")
    assert "Hindi" in router.last_prompt  # explicit response-language directive injected


@pytest.mark.asyncio
async def test_combined_labels_both_sources():
    router = _ScriptedRouter("Program info [KB 0]; the report says [DOC 0].")
    di, ws = _di(router=router)
    await ws.add_document("s", "report.txt", b"revenue budget timeline internship")
    kb = [("Skills4Future is a green-skills program.", object())]
    ans = await di.answer_combined("s", "internship", kb_snippets=kb, language="en")
    assert ans.source is AnswerSource.COMBINED
    assert "KNOWLEDGE BASE" in router.last_prompt and "UPLOADED DOCUMENT" in router.last_prompt
