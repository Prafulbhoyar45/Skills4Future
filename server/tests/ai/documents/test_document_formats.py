"""DOCX / PPTX parsing — round-trips a generated file through the parser.

Skips cleanly (not fabricates) if python-docx / python-pptx are not installed, so the honest
activation boundary is visible in the test report rather than hidden.
"""

from __future__ import annotations

import io

import pytest

from app.ai.documents.contracts import DocumentFormat
from app.ai.documents.parser import parse


def test_parse_docx_roundtrip():
    docx = pytest.importorskip("docx", reason="python-docx not installed (activation boundary)")
    d = docx.Document()
    d.add_heading("Partners", level=1)
    d.add_paragraph("The partners are Shell India and Edunet Foundation.")
    d.add_heading("Eligibility", level=1)
    d.add_paragraph("Students need a laptop and internet.")
    buf = io.BytesIO()
    d.save(buf)
    doc = parse("brief.docx", buf.getvalue())
    assert doc.fmt is DocumentFormat.DOCX
    assert any("Shell" in p.text for p in doc.pages)
    assert any(p.section == "Partners" for p in doc.pages)
    assert any(p.section == "Eligibility" for p in doc.pages)


def test_parse_pptx_roundtrip():
    pptx = pytest.importorskip("pptx", reason="python-pptx not installed (activation boundary)")
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Eligibility"
    slide.placeholders[1].text = "Students need a laptop and internet."
    buf = io.BytesIO()
    prs.save(buf)
    doc = parse("deck.pptx", buf.getvalue())
    assert doc.fmt is DocumentFormat.PPTX
    assert doc.pages[0].page_no == 1
    assert "laptop" in doc.pages[0].text.lower()
    assert doc.pages[0].section == "Eligibility"
