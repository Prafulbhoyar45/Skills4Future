"""RC1 remediation H-4: quarantined documents are excluded; image-only PDFs stay excluded.

Guards two behaviours that must never regress:
* a document under a ``_quarantine`` folder is never discovered (so it can never be embedded);
* an image-only/scanned PDF is skipped and REPORTED rather than OCR'd or repaired.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.ingestion.connectors.pdf import QUARANTINE_DIR, PdfConnector

KNOWLEDGE_SOURCES = Path(__file__).resolve().parents[2] / "knowledge_sources"
pytestmark = pytest.mark.skipif(
    not KNOWLEDGE_SOURCES.exists(), reason="knowledge_sources repository not present"
)


@pytest.mark.unit
def test_quarantined_documents_are_not_discovered() -> None:
    connector = PdfConnector(root=KNOWLEDGE_SOURCES)
    discovered = connector.discover().discovered
    assert discovered, "discovery returned nothing — fixture problem"
    offenders = [d for d in discovered if f"/{QUARANTINE_DIR}/" in d or d.endswith(QUARANTINE_DIR)]
    assert not offenders, f"quarantined documents leaked into discovery: {offenders}"


@pytest.mark.unit
def test_mislabelled_internship_2_is_quarantined() -> None:
    """The specific RC1 document must not be ingestible from its old location."""
    connector = PdfConnector(root=KNOWLEDGE_SOURCES)
    discovered = connector.discover().discovered
    assert not any("internships/internship_2/internship_2_v1.pdf" in d for d in discovered)


@pytest.mark.unit
def test_quarantined_file_is_retained_on_disk() -> None:
    """Quarantine must be non-destructive: the document is preserved for audit."""
    quarantined = KNOWLEDGE_SOURCES / QUARANTINE_DIR / "internship_2_v1.pdf"
    assert quarantined.exists(), "quarantine must retain the document, not delete it"
    assert (KNOWLEDGE_SOURCES / QUARANTINE_DIR / "README.md").exists()


@pytest.mark.unit
def test_image_only_pdf_is_skipped_and_reported_without_ocr() -> None:
    connector = PdfConnector(root=KNOWLEDGE_SOURCES)
    state = connector.discover()
    list(connector.crawl(state))  # drive extraction
    image_only = [i for i in connector.issues if i.kind == "image_only"]
    assert image_only, "expected the known image-only PDF to be detected"
    for issue in image_only:
        assert "0 extractable characters" in issue.detail or "likely scanned" in issue.detail
        # the document must NOT have produced an ingestible record
        assert all(doc.path != issue.path for doc in connector.documents)


@pytest.mark.unit
def test_every_ingested_document_has_extractable_text() -> None:
    connector = PdfConnector(root=KNOWLEDGE_SOURCES)
    state = connector.discover()
    list(connector.crawl(state))
    assert connector.documents, "no documents ingested — fixture problem"
    for doc in connector.documents:
        assert doc.pages > 0 and doc.text_chars > 0
