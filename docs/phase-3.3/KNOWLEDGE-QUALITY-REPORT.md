# Knowledge Quality Report — KB v1.0

**Date:** 2026-07-22 · **Corpus:** 16 documents from https://skills4future.in/ · **Method:** full-corpus + sampled audit (Step 9)

---

## 1. Corpus-wide audit (all 16 documents)

| Dimension | Result |
|-----------|--------|
| **Title preservation** | 16/16 begin with an H1 title line ✅ |
| **Heading preservation** | 244 headings total (1–41/doc); hierarchy retained ✅ |
| **Table conversion** | 24 GitHub-flavored Markdown tables across the corpus ✅ |
| **HTML leakage** | **0** residual tags in any document ✅ |
| **Language detection** | 16/16 = `en` (site is English) ✅ |
| **Checksum integrity** | 16/16 `normalized_checksum == sha256(content.md)` (independently re-verified) ✅ |
| **Determinism** | 16/16 identical across two crawls ✅ |
| **Duplicate removal** | 1 near-duplicate (`/internship5`) excluded ✅ |

## 2. Sampled deep inspection

**Table (about-program)** — clean GFM with header + separator + data rows:
```
|  | Technical Skills | Professional Skills | Capstone Project | Total Hours |
| --- | --- | --- | --- | --- |
| Engineering | 100 | 20 | 40 | 160 |
```

**FAQ (faqs)** — question headings + bulleted eligibility lists preserved:
```
#### 1. Who is eligible for the Foundation course?
- Be 17 years or older.
- Be enrolled in year 2,3 or 4 of an engineering stream …
```

**Homepage** — program description prose intact, boilerplate (nav/menu/footer) removed:
> "Skills4Future program is a collaboration between Shell India Markets Private Limited and the Edunet
> Foundation, aims to empower youth … with Green skills through Artificial Intelligence (AI) …"

## 3. Metadata correctness

Per-document metadata carries `document_id`, `source`, `url`, `canonical_url`, `title`, `language`,
`page_type`, `category`, `connector_version` (3.1.0), and embedded `markdown`. Page-type
classification is accurate (homepage/about/faq/contact/program). Categories: program ×14, about ×1,
faq ×1, contact ×1.

## 4. Findings & observations (non-blocking)

| # | Observation | Severity | Recommendation |
|---|-------------|----------|----------------|
| Q1 | 9 near-identical "Internship" batch pages (internship, internship2–6, internship*-2025-26), 1.9k–2.7k words each, high mutual overlap; only `/internship5` tripped the near-dup threshold. | Low | Consider tightening the near-dup Jaccard threshold or canonicalizing batch pages, so retrieval isn't dominated by redundant internship variants. Tracked as **KB-DUP-01**. |
| Q2 | 3 thin but valid docs (program-partners 15w, gallery 14w, contact 31w) — mostly link/image pages. | Info | Acceptable; low retrieval value. Optionally raise min-word threshold. |
| Q3 | Numeric stat blocks render as `# 0` headings + label paragraphs (animated counters on the live page show "0" server-side). | Info | Cosmetic; does not affect grounding. |

## 5. Verdict

Knowledge quality for KB v1.0 is **production-acceptable**: clean Markdown, zero HTML leakage,
faithful headings/tables/lists, correct metadata and language, deterministic and checksum-verified.
The only substantive follow-up is internship-page redundancy (KB-DUP-01), which is a tuning item, not
a correctness defect.
