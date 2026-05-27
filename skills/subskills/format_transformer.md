---
name: format_transformer
description: Convert documents between formats — PDF → Word, slides → doc, doc → slides, Markdown → Confluence, spreadsheet → narrative, web page → PDF, etc. Preserves structure, citations, tables, and images appropriate to the target format. Use when content is in the wrong shape for its next reader.
---

# transform-format

Convert documents from one format to another while preserving meaning, structure, and as much fidelity as the target format allows. Handles structural transformations (slides ↔ docs ↔ spreadsheets) and file-format conversions (PDF, DOCX, PPTX, HTML, Markdown, XLSX).

## When to use

Invoke this skill when:
- A PDF needs to become an editable Word doc
- A slide deck needs to become a written report (or vice versa)
- A spreadsheet of findings needs to become a narrative section
- A Confluence page needs to become a printable PDF or Word doc
- Markdown source needs to publish to multiple targets (PDF, DOCX, HTML)
- A web page needs to become a clean PDF for archive

## Inputs

- **source** (required): file or content
- **source_format**: auto-detect default
- **target_format** (required): `pdf`, `docx`, `pptx`, `xlsx`, `html`, `markdown`, `confluence`, `notion`, `gdocs`, `epub`
- **structural_transform** (optional): `doc_to_slides`, `slides_to_doc`, `table_to_narrative`, `narrative_to_table`, `flat_to_outline`
- **template** (optional): corporate template / reference doc
- **preserve** (optional): images, tables, links, footnotes, comments, tracked changes
- **page_setup** (optional): page size, margins, orientation
- **output_format** (always required): the target file output

## Format-conversion playbook

| From → To | Tool / approach |
|---|---|
| Any → PDF | `pandoc -t pdf` (LaTeX), `weasyprint` (HTML/CSS), or LibreOffice headless |
| PDF → DOCX | `pdf2docx` (Python) for layout; ocrmypdf first for scanned |
| DOCX → PDF | LibreOffice headless or `pandoc` |
| PPTX → PDF | LibreOffice headless |
| Markdown → DOCX/PDF/HTML/PPTX | `pandoc` with reference templates |
| DOCX → Markdown | `pandoc -f docx -t gfm --extract-media=media/` or `mammoth` |
| HTML → Markdown | `pandoc`, `markdownify`, or `trafilatura` |
| HTML → PDF | `weasyprint`, `wkhtmltopdf`, or browser print-to-PDF |
| XLSX → CSV/JSON/Parquet | Pandas / openpyxl |
| Slides → Doc | Use slide titles + bodies + notes as outline; speaker notes become prose |
| Doc → Slides | Use H1/H2 as slide titles; bullets per body paragraph; one idea per slide |
| Table → Narrative | Highlight + paragraph synthesis per row group |
| Narrative → Table | Extract entities + attributes into rows; emit XLSX/CSV |

## Workflow

1. **Ingest** — route source via [[read-pdf]] / [[read-docx]] / [[read-pptx]] / [[read-xlsx]] / [[read-webpage]] to get structured content
2. **Pick the right tool** per the table above — `pandoc` is the workhorse; LibreOffice headless for Office-only formats
3. **Preserve structure**:
   - Headings → headings (don't flatten)
   - Lists → lists (preserve nesting)
   - Tables → tables (preserve merged cells where target supports it)
   - Images → embedded or referenced (extract to media/ then re-embed)
   - Hyperlinks → preserved
   - Footnotes → preserved or converted to endnotes per target convention
4. **Apply template** when provided (corporate fonts, colors, headers, footers, cover page)
5. **Structural transforms** (when needed):
   - **Doc → Slides**: derive outline from headings; allocate one slide per H2 or per logical idea; bullets ≤6 words; long paragraphs become speaker notes; one chart per slide if table-heavy
   - **Slides → Doc**: speaker notes become prose; slide titles become H2s; bullets become sentences; charts captioned and referenced
   - **Table → Narrative**: cluster rows by dimension; write paragraphs with figures inline; preserve totals
   - **Narrative → Table**: extract entity + attribute pairs; one row per entity; flag inferences
6. **Quality pass**:
   - Page breaks land sensibly
   - Tables don't overflow margins
   - Images sized appropriately
   - Embedded fonts / required by template
   - Hyperlinks active
   - TOC regenerated if applicable
7. **Output** — file in target format + a brief log of what was preserved and what was lost

## Example commands

```bash
# Markdown → DOCX with corporate template
pandoc -f gfm -t docx --reference-doc=template.docx input.md -o output.docx

# DOCX → Markdown extracting media
pandoc -f docx -t gfm --extract-media=media/ input.docx -o output.md

# PDF → DOCX (native)
python -c "from pdf2docx import Converter; c = Converter('input.pdf'); c.convert('output.docx'); c.close()"

# Anything → PDF via LibreOffice
libreoffice --headless --convert-to pdf input.pptx

# HTML → clean PDF
weasyprint input.html output.pdf
```

## Output contract

```json
{
  "source_format": "pdf",
  "target_format": "docx",
  "output_path": "output.docx",
  "preserved": ["headings", "tables", "images", "hyperlinks"],
  "lost_or_reduced": ["page-perfect layout", "exact font kerning"],
  "warnings": ["3 tables had non-rectangular structure; converted to nested tables in DOCX"]
}
```

## Edge cases & failure modes

- **Scanned PDF** — run OCR first ([[read-image]] / `ocrmypdf`)
- **PDF with complex layout** (multi-column, magazine-style) — reading order may need manual fix
- **PPTX with custom layouts** — preserve master slides; flag if reference template lacks layouts
- **DOCX with tracked changes / comments** — preserve or flatten per user request; default = preserve
- **Equations** — LaTeX in source → render; PDF math → may need OCR + rebuild
- **Embedded videos / audio** — usually lost in PDF; surface filenames in output
- **Right-to-left documents** — preserve directionality in target; warn if target format limited
- **Very large files** — stream / chunked processing; warn about runtime
- **Custom fonts** — embed or substitute; do not silently swap if brand identity at stake
- **Password-protected source** — ask for password
- **Doc → Slides without enough structure** — surface that source needs structural cues; propose outline first

## Disclaimers

- Lossy conversions are inherent for some pairs — surface what's lost
- Hand-craft final output for high-stakes deliverables (board, customer, legal)

## Related skills

- [[read-pdf]] / [[read-docx]] / [[read-pptx]] / [[read-xlsx]] / [[read-webpage]] — to ingest
- [[transform-style]] — when also changing tone
- [[transform-length]] — when also resizing
- [[write-presentation]] — when doc → slides needs full rewriting
- [[write-report]] — when slides → doc needs full prose treatment
