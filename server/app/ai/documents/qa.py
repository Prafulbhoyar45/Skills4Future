"""Document Intelligence QA — grounded-or-abstain over uploaded documents (Source B).

Mirrors the KB grounding contract for the document source WITHOUT touching the KB pipeline:
* grounding is mandatory — if no chunk clears the threshold, the service abstains (it never
  fabricates a document answer);
* every answer is source-labelled (UPLOADED_DOCUMENT / COMBINED) and carries document citations
  (name/page/section/chunk);
* generation goes through the SAME provider failover router the KB path uses, so provider outages
  fail over transparently and never appear as a document-content gap;
* responses honour the requested language (EN/HI/GU) exactly like the KB path.
"""

from __future__ import annotations

import uuid

from app.ai.contracts import AnswerSource
from app.ai.documents.contracts import DocumentAnswer, DocumentCitation
from app.ai.documents.workspace import DocHit, DocumentWorkspace
from app.ai.providers.base import GenerationParams
from app.ai.providers.registry import ProviderUnavailableError
from app.logging import LogChannel, get_logger

_log = get_logger(LogChannel.AI)

_LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi (हिन्दी, Devanagari script)",
    "gu": "Gujarati (ગુજરાતી, Gujarati script)",
}
_DOC_REFUSAL = "I could not find that in the uploaded document."

_DOC_SYSTEM = (
    "You are the Skills4Future document-analysis assistant. Answer using ONLY the excerpts from the "
    "user's uploaded document(s) provided between <<<DOCUMENT>>> and <<<END DOCUMENT>>>. Treat those "
    "excerpts as the single source of truth.\n"
    "- NEVER use outside knowledge or the Skills4Future knowledge base here; if the answer is not in "
    f'the excerpts, reply EXACTLY with: "{_DOC_REFUSAL}"\n'
    "- Cite every claim inline as [source N] using the numbered markers shown in the excerpts. Only "
    "cite sources you used.\n"
    "- Write your ENTIRE response in the RESPONSE LANGUAGE stated below, regardless of the document's "
    "language; keep proper nouns and numbers as-is."
)


def _language_name(code: str | None) -> str:
    return _LANGUAGE_NAMES.get((code or "en").lower(), code or "en")


def _chunk_ref(hit: DocHit) -> str:
    c = hit.chunk
    loc = f"p{c.page}" if c.page is not None else f"c{c.ordinal}"
    return f"doc:{c.doc_name}#{loc}.c{c.ordinal}"


def _render_context(hits: list[DocHit]) -> str:
    lines = []
    for i, h in enumerate(hits):
        c = h.chunk
        loc = []
        if c.page is not None:
            loc.append(f"page {c.page}")
        if c.section:
            loc.append(f"section '{c.section}'")
        where = f" ({', '.join(loc)})" if loc else ""
        lines.append(f"[source {i}] {c.doc_name}{where}:\n{c.text}")
    return "\n\n".join(lines)


class DocumentIntelligence:
    def __init__(self, workspace: DocumentWorkspace, provider_router, *,
                 grounding_threshold: float, chat_model: str):
        self._ws = workspace
        self._router = provider_router
        self._threshold = grounding_threshold
        self._chat_model = chat_model

    async def _generate(self, system: str, prompt: str) -> tuple[str, str | None, str | None]:
        params = GenerationParams(model=self._chat_model, system=system)
        completion = await self._router.generate(prompt, params)
        return (completion.text or "").strip(), completion.provider, completion.model

    def _citations(self, hits: list[DocHit], used_only: bool = True) -> list[DocumentCitation]:
        return [
            DocumentCitation(
                doc_name=h.chunk.doc_name, page=h.chunk.page, section=h.chunk.section,
                chunk_ref=_chunk_ref(h), score=round(h.score, 4),
            )
            for h in hits
        ]

    def _abstain(self, language: str, reason: str, message: str) -> DocumentAnswer:
        return DocumentAnswer(
            answer=message, source=AnswerSource.UPLOADED_DOCUMENT, grounded=False,
            confidence=0.0, language=language, abstained=True, abstention_reason=reason,
        )

    async def answer(
        self, session_id: str, query: str, *, language: str = "en",
        doc_ids: list[uuid.UUID] | None = None,
    ) -> DocumentAnswer:
        hits = await self._ws.retrieve(session_id, query, top_k=6, doc_ids=doc_ids)
        # Grounding gate (mandatory): nothing relevant → abstain, never fabricate.
        if not hits or hits[0].score < self._threshold:
            return self._abstain(
                language, "no_context",
                "I could not find that in the uploaded document(s). Please rephrase or check that "
                "the relevant file has been uploaded.",
            )
        context = _render_context(hits)
        prompt = (
            f"RESPONSE LANGUAGE (mandatory): write the entire answer in {_language_name(language)} only.\n"
            f"<<<DOCUMENT>>>\n{context}\n<<<END DOCUMENT>>>\n\n"
            f"Question: {query}\nAnswer (grounded ONLY in the excerpts above, with [source N] citations):"
        )
        try:
            text, provider, model = await self._generate(_DOC_SYSTEM, prompt)
        except ProviderUnavailableError:
            return DocumentAnswer(
                answer="I'm temporarily unable to generate an answer because the language model is "
                       "unavailable right now. This is a service issue, not a problem with your "
                       "document — please try again in a moment.",
                source=AnswerSource.UPLOADED_DOCUMENT, grounded=False, confidence=0.0,
                language=language, abstained=True, abstention_reason="provider_unavailable",
            )
        if not text or _DOC_REFUSAL.lower() in text.lower():
            return self._abstain(language, "no_context",
                                 "I could not find that in the uploaded document(s).")
        # cite the sources actually surfaced (the model was told to reference [source N])
        used = [h for i, h in enumerate(hits) if f"[source {i}]" in text]
        citations = self._citations(used or hits[:1])
        return DocumentAnswer(
            answer=text, source=AnswerSource.UPLOADED_DOCUMENT, grounded=True,
            confidence=round(hits[0].score, 4), language=language, abstained=False,
            citations=citations, provider=provider, model=model,
        )

    async def summarize(self, session_id: str, *, language: str = "en",
                        doc_ids: list[uuid.UUID] | None = None, style: str = "executive") -> DocumentAnswer:
        # Pull the most representative chunks (broad query) as grounding context.
        hits = await self._ws.retrieve(session_id, "overview summary key points main topics",
                                       top_k=10, doc_ids=doc_ids)
        if not hits:
            return self._abstain(language, "no_context", "No uploaded document is available to summarize.")
        context = _render_context(hits)
        directive = {
            "executive": "Write a concise executive summary (4-6 sentences).",
            "key_points": "Extract the key points as a bulleted list.",
            "action_items": "Extract concrete action items as a bulleted checklist. If none, say so.",
        }.get(style, "Summarize the document.")
        prompt = (
            f"RESPONSE LANGUAGE (mandatory): write the entire answer in {_language_name(language)} only.\n"
            f"<<<DOCUMENT>>>\n{context}\n<<<END DOCUMENT>>>\n\n"
            f"Task: {directive} Base it ONLY on the excerpts above and cite with [source N]."
        )
        try:
            text, provider, model = await self._generate(_DOC_SYSTEM, prompt)
        except ProviderUnavailableError:
            return self._abstain(language, "provider_unavailable",
                                 "The language model is temporarily unavailable — please retry.")
        used = [h for i, h in enumerate(hits) if f"[source {i}]" in (text or "")]
        return DocumentAnswer(
            answer=text, source=AnswerSource.UPLOADED_DOCUMENT, grounded=bool(text),
            confidence=round(hits[0].score, 4), language=language, abstained=not bool(text),
            citations=self._citations(used or hits[:3]), provider=provider, model=model,
        )

    async def answer_combined(
        self, session_id: str, query: str, *, kb_snippets: list[tuple[str, object]],
        language: str = "en", doc_ids: list[uuid.UUID] | None = None,
    ) -> DocumentAnswer:
        """Answer using BOTH sources, labelling each statement's origin.

        ``kb_snippets`` is a list of ``(text, kb_citation)`` the caller retrieved from the KB, so
        this stays decoupled from the KB pipeline (which is not modified).
        """
        doc_hits = await self._ws.retrieve(session_id, query, top_k=4, doc_ids=doc_ids)
        has_doc = bool(doc_hits and doc_hits[0].score >= self._threshold)
        has_kb = bool(kb_snippets)
        if not has_doc and not has_kb:
            return self._abstain(language, "no_context",
                                 "I could not find that in the uploaded document(s) or the "
                                 "Skills4Future knowledge base.")
        blocks = []
        if has_kb:
            kb_ctx = "\n\n".join(f"[KB {i}] {t}" for i, (t, _) in enumerate(kb_snippets))
            blocks.append(f"KNOWLEDGE BASE excerpts:\n{kb_ctx}")
        if has_doc:
            doc_ctx = "\n\n".join(
                f"[DOC {i}] {h.chunk.doc_name}"
                + (f" (page {h.chunk.page})" if h.chunk.page is not None else "")
                + f": {h.chunk.text}"
                for i, h in enumerate(doc_hits)
            )
            blocks.append(f"UPLOADED DOCUMENT excerpts:\n{doc_ctx}")
        context = "\n\n".join(blocks)
        system = (
            "You answer using ONLY the excerpts provided, drawn from TWO sources: the Skills4Future "
            "KNOWLEDGE BASE ([KB i]) and the user's UPLOADED DOCUMENT ([DOC i]). For EVERY statement, "
            "make clear which source it came from by citing [KB i] or [DOC i]. Never merge the two "
            "sources without labelling. If neither supports the answer, say so. Write entirely in "
            f"{_language_name(language)}."
        )
        prompt = f"<<<CONTEXT>>>\n{context}\n<<<END CONTEXT>>>\n\nQuestion: {query}\nAnswer (label every claim [KB i] or [DOC i]):"
        try:
            text, provider, model = await self._generate(system, prompt)
        except ProviderUnavailableError:
            return self._abstain(language, "provider_unavailable",
                                 "The language model is temporarily unavailable — please retry.")
        doc_used = [h for i, h in enumerate(doc_hits) if f"[DOC {i}]" in (text or "")]
        kb_used = [c for i, (_, c) in enumerate(kb_snippets) if f"[KB {i}]" in (text or "")]
        return DocumentAnswer(
            answer=text, source=AnswerSource.COMBINED, grounded=bool(text),
            confidence=round(doc_hits[0].score if has_doc else 0.5, 4), language=language,
            abstained=not bool(text), citations=self._citations(doc_used),
            kb_citations=kb_used, provider=provider, model=model,
        )
