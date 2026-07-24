# Quarantined Source Documents

Documents in this folder are **retained for audit and provenance but are NEVER ingested**.
`PdfConnector.discover()` skips any path containing a `_quarantine` segment, so quarantined files
cannot reach registration, chunking, embedding or the vector store.

Nothing here is deleted, edited, repaired or OCR'd — quarantine is reversible: an owner who fixes
or re-files a document simply moves it back into the correct domain folder and re-runs
`crawl --source pdf`.

## Register

| Document | Quarantined | Reason | Severity | Required action |
|----------|:-----------:|--------|:--------:|-----------------|
| `internship_2_v1.pdf` | 2026-07-24 | **Mislabelled content.** The file is filed as an Internship-2 source but its extracted text opens: *"Skills4Future Internship Knowledge Base (Compiled) — This PDF consolidates the internship information you provided across Internships 1–6."* It is a 2-page, 345-word cross-cohort summary, not an Internship-2 document. Ingested under the title "Internship 2" it mis-attributes all-cohort content to cohort 2, and it was observed as a citation source for a cohort-specific question. | High (RC1 finding) | Supply a genuine Internship-2 source document; optionally re-file this one as a clearly-titled cross-cohort summary in a non-cohort folder. |

## Related: image-only documents (NOT quarantined)

`faculty_development_program_1_v1.pdf` remains in its domain folder. It is **image-only**
(4 pages, 0 extractable characters) and is excluded automatically at discovery time by the
connector's `image_only` detection and reported in the ingestion output. **No OCR is performed**, in
line with the standing rule that documents are never repaired or rewritten. To make that content
available, supply a text-bearing version of the PDF.
