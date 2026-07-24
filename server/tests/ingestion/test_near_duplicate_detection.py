"""RC1 remediation H-3: semantic near-duplicate detection before embedding.

Reproduces the exact defect: the same knowledge captured from two different sources (a website page
and a PDF re-capture) has DIFFERENT bytes, so content-hash dedup accepts both, producing competing
vectors and measurably degrading retrieval. Detection must be similarity-based, not hash-based.
"""

from __future__ import annotations

import hashlib

import pytest

from app.ingestion.loader.near_duplicates import (
    DEFAULT_NEAR_DUPLICATE_THRESHOLD,
    KnowledgeBaseDeduplicator,
)

WEBSITE_DOC = (
    "# Program Partners\n\n"
    "The Skills4Future programme is delivered in partnership with Shell India Markets Private "
    "Limited and the Edunet Foundation, in collaboration with AICTE. Partners provide industry "
    "mentorship, curriculum input and green-skilling expertise for participating students."
)
# Same knowledge, re-captured as a PDF: whitespace/heading differ, so the byte hash differs.
PDF_RECAPTURE = (
    "Skills4Future Program Partners\n"
    "The Skills4Future programme is delivered in partnership with Shell India Markets Private "
    "Limited and the Edunet Foundation, in collaboration with AICTE. Partners provide industry "
    "mentorship, curriculum input and green-skilling expertise for participating students.\n"
)
UNRELATED_DOC = (
    "# Internship 5 — Weekly Milestones\n\n"
    "Week 1 covers project planning and data preparation. Week 2 covers model selection and "
    "building. Week 3 covers evaluation and optimisation. Week 4 is the final presentation."
)


@pytest.mark.unit
def test_hash_dedup_alone_would_accept_the_duplicate() -> None:
    """Establishes WHY similarity detection is required: the hashes genuinely differ."""
    a = hashlib.sha256(WEBSITE_DOC.encode()).hexdigest()
    b = hashlib.sha256(PDF_RECAPTURE.encode()).hexdigest()
    assert a != b, "fixture invalid: bytes must differ for this regression to be meaningful"


@pytest.mark.unit
def test_detects_cross_source_near_duplicate() -> None:
    dedup = KnowledgeBaseDeduplicator([("doc-1", "Program Partners", WEBSITE_DOC)])
    match = dedup.find_duplicate(PDF_RECAPTURE)
    assert match is not None, "PDF re-capture of an indexed page must be flagged"
    assert match.document_id == "doc-1"
    assert match.similarity >= DEFAULT_NEAR_DUPLICATE_THRESHOLD


@pytest.mark.unit
def test_distinct_knowledge_is_not_flagged() -> None:
    dedup = KnowledgeBaseDeduplicator([("doc-1", "Program Partners", WEBSITE_DOC)])
    assert dedup.find_duplicate(UNRELATED_DOC) is None


@pytest.mark.unit
def test_empty_input_is_not_a_duplicate() -> None:
    dedup = KnowledgeBaseDeduplicator([("doc-1", "Program Partners", WEBSITE_DOC)])
    assert dedup.find_duplicate("") is None
    assert dedup.find_duplicate("   \n ") is None


@pytest.mark.unit
def test_in_batch_duplicates_are_caught_after_add() -> None:
    """A batch containing the same knowledge twice must not index it twice."""
    dedup = KnowledgeBaseDeduplicator([])
    assert dedup.find_duplicate(WEBSITE_DOC) is None
    dedup.add("doc-new", "Program Partners", WEBSITE_DOC)
    assert dedup.find_duplicate(PDF_RECAPTURE) is not None
    assert dedup.corpus_size == 1


@pytest.mark.unit
def test_threshold_is_configurable() -> None:
    from app.ingestion.deduplicator import jaccard

    strict = KnowledgeBaseDeduplicator(
        [("doc-1", "Program Partners", WEBSITE_DOC)], threshold=0.999
    )
    assert strict.find_duplicate(PDF_RECAPTURE) is None  # near-identical, but not identical

    # Lowering the threshold to at/below the measured similarity must accept the same pair.
    measured = jaccard(PDF_RECAPTURE, WEBSITE_DOC)
    lenient = KnowledgeBaseDeduplicator(
        [("doc-1", "Program Partners", WEBSITE_DOC)], threshold=measured
    )
    assert lenient.find_duplicate(PDF_RECAPTURE) is not None


@pytest.mark.unit
def test_best_match_is_returned() -> None:
    dedup = KnowledgeBaseDeduplicator(
        [
            ("doc-far", "Other", UNRELATED_DOC),
            ("doc-near", "Program Partners", WEBSITE_DOC),
        ]
    )
    match = dedup.find_duplicate(PDF_RECAPTURE)
    assert match is not None and match.document_id == "doc-near"
