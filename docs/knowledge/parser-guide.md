# Parser Guide (EDD §6)

`app/knowledge/parsers/`. Converts raw bytes → normalized structural blocks for the
(later) chunking stage. **No OCR, no AI, no external parsing libraries in this phase.**

## Contracts
- `Parser` (ABC): `parse(raw, content_type) → ParsedDocument`.
- `ParsedDocument`: `text`, `blocks` (`ContentBlock` of HEADING/PARAGRAPH/CODE/TABLE), `language_hint`.
- `ParserRegistry`: resolves a parser by `DocumentSourceFormat`; unsupported → `UnsupportedFormatError`.

## Parsers
| Format | Parser | Status |
|--------|--------|--------|
| TEXT | `PlainTextParser` | working (stdlib) |
| TEXT (opt-in) | `MarkdownParser` | interface (maps to TEXT; not default) |
| HTML | `HtmlParser` | working (stdlib tag stripping; skips script/style) |
| PDF | `PdfParser` | placeholder → `NotImplementedError` |
| DOCX | `DocxParser` | placeholder → `NotImplementedError` |

PDF/DOCX real parsing (with libraries) lands with the ingestion worker in a later phase.

## Normalization (`NormalizationPipeline`)
Deterministic cleaning: Unicode NFC, whitespace collapse, heading detection (markdown `#`
+ ALL-CAPS short lines), paragraph segmentation, **code-block preservation** (fenced),
table placeholder (pipe rows → TABLE blocks). Does **not** generate chunks.
