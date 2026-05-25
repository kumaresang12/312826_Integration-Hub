---
name: pdf_content_extractor
description: Pull structured content out of any PDF — text, tables, figures, form fields, metadata, and bookmarks. Use when the user provides a PDF and wants the contents extracted, summarized, or transformed into structured data (JSON, CSV, Markdown). Handles native-text PDFs and scanned/image PDFs (delegates OCR to read-image when needed).
---

# read-pdf

Extract structured content from PDF documents. Handles both born-digital PDFs (selectable text) and scanned PDFs (image-only pages requiring OCR).

## When to use

Invoke this skill when:
- The user supplies a `.pdf` file or URL pointing at one
- The user asks to "read", "extract", "parse", "summarize", "convert", or "tabulate" a PDF
- A downstream skill needs PDF content as input (chain into [[read-image]] for scanned pages, [[read-xlsx]] when exporting tables)

## Inputs

- **file_path** (required): absolute path to a `.pdf` file, or a URL
- **pages** (optional): page range like `"1-5"`, `"3"`, `"10-20"`. Default = all pages.
- **mode** (optional): `text` (default), `tables`, `figures`, `forms`, `all`
- **output_format** (optional): `markdown` (default), `json`, `csv` (tables only), `plaintext`

## Extraction targets

1. **Text** — body text in reading order, headings, lists, footnotes
2. **Tables** — preserve row/column structure; export as CSV or Markdown tables
3. **Figures / Images** — extract embedded images with captions; produce alt-text via [[read-image]]
4. **Form fields** — name, type, value for AcroForm / XFA fields
5. **Metadata** — title, author, creation date, page count, producer
6. **Structure** — bookmarks/outline, page labels, table of contents
7. **Annotations** — highlights, comments, sticky notes

## Workflow

1. **Detect PDF type**
   - If `pdftotext` produces empty/near-empty output → scanned PDF → route pages through [[read-image]] for OCR
   - Otherwise → native-text PDF → parse directly

2. **Pick the right tool**
   - Native text + simple layout: `pdftotext` or `pypdf` / `pdfplumber`
   - Complex tables: `pdfplumber` (Python) or `tabula-py` (Java-backed)
   - Forms: `pypdf` AcroForm API or `pdfminer.six`
   - Layout-aware extraction (headers, columns): `pdfplumber` + custom heuristics, or `unstructured`
   - Scanned: `tesseract` via [[read-image]], or `ocrmypdf` for full-PDF OCR

3. **Preserve structure**
   - Keep reading order across multi-column layouts (sort by column then by y-coordinate)
   - Render headings as `#`/`##`/`###` based on font size clustering
   - Preserve lists, code blocks (monospace fonts), and footnotes

4. **Tables**
   - Detect ruling lines and whitespace gaps to infer cells
   - Validate: column count must be consistent across rows; if not, prompt user
   - Output as GitHub-flavored Markdown table or CSV

5. **Handle large PDFs**
   - If > 50 pages and user didn't specify a range, ask which pages or summarize first
   - Stream page-by-page rather than loading the whole document

## Example commands

```bash
# Quick text dump (native PDF)
pdftotext -layout input.pdf -

# Python: structured extraction
python -c "
import pdfplumber
with pdfplumber.open('input.pdf') as pdf:
    for page in pdf.pages:
        print(page.extract_text())
        for table in page.extract_tables():
            print(table)
"

# OCR a scanned PDF in place
ocrmypdf --rotate-pages --deskew input.pdf output.pdf
```

## Output contract

Return a single JSON object (or Markdown document if `output_format=markdown`):

```json
{
  "metadata": {"title": "...", "author": "...", "pages": 42},
  "pages": [
    {"page": 1, "text": "...", "tables": [[["A","B"],["1","2"]]], "figures": []}
  ],
  "forms": [{"field": "name", "value": "Jane"}],
  "outline": [{"title": "Chapter 1", "page": 3}]
}
```

## Edge cases & failure modes

- **Encrypted PDF** — if password-protected, ask the user for the password; do not attempt to bypass
- **Corrupted PDF** — try `pdftk input.pdf output fixed.pdf` repair first, then retry
- **Mixed native+scanned pages** — process page-by-page, OCR only the image pages
- **Right-to-left scripts** — preserve directionality; do not reverse character order
- **Math / equations** — extract as LaTeX where possible (e.g. via `pdf2htmlEX` + MathJax markup), otherwise flag as `[equation]`
- **Very large files (>500MB)** — stream pages; warn the user about expected runtime

## Related skills

- [[read-image]] — OCR for scanned pages
- [[read-xlsx]] — when extracted tables should land in a spreadsheet
- [[read-docx]] — when the user actually wants to edit, convert PDF → DOCX first
