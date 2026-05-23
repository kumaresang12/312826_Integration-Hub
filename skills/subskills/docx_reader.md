---
name: docx_reader
description: Parse Word documents (.docx, .doc) preserving structure — headings, lists, tables, footnotes, tracked changes, comments, embedded images, and styles. Use when the user supplies a Word document and wants the content extracted, summarized, converted, or analyzed. Preserves logical hierarchy so downstream tasks can reason about sections.
---

# read-docx

Parse Microsoft Word documents while preserving the document's logical structure: heading hierarchy, lists, tables, footnotes, endnotes, tracked changes, comments, and embedded media.

## When to use

Invoke this skill when:
- The user supplies a `.docx`, `.docm`, or legacy `.doc` file
- The user wants headings, sections, tables, comments, or tracked changes extracted
- A workflow needs Word content as structured Markdown or JSON
- Compliance/review tasks need to surface every comment and revision

## Inputs

- **file_path** (required): absolute path to a `.docx`/`.doc` file
- **mode** (optional): `text` (default), `structured`, `tracked-changes`, `comments`, `all`
- **output_format** (optional): `markdown` (default), `json`, `plaintext`
- **include_styles** (optional): `true`/`false` — emit style names for each paragraph

## Extraction targets

1. **Body text** in reading order with heading levels (`# H1` … `###### H6`)
2. **Lists** — bullets and numbered, preserving nesting depth
3. **Tables** — full row/column structure, including merged cells
4. **Footnotes & endnotes** — linked back to their anchor with `[^n]` syntax
5. **Tracked changes** — insertions, deletions, format changes, author, timestamp
6. **Comments** — text, author, anchor range, replies/threads
7. **Embedded images** — extract to disk; produce alt-text via [[read-image]]
8. **Styles** — character + paragraph style names (useful for templated docs)
9. **Document properties** — title, author, last modified, revision count
10. **Headers & footers** — per section, including page numbers and field codes
11. **Hyperlinks** — preserve URL and link text

## Workflow

1. **Pick the parser**
   - `.docx` (preferred): use `python-docx` or `mammoth` (Markdown conversion)
   - `.doc` (legacy binary): convert first with `libreoffice --headless --convert-to docx`, then process
   - Need tracked changes / comments: drop down to raw XML (`docx` is a zip of XML)

2. **Walk the document tree**
   - Iterate `document.xml` paragraphs in order; for each, read `pStyle` to determine heading level
   - For tables, walk `<w:tbl>` → `<w:tr>` → `<w:tc>`; track `gridSpan` and `vMerge` for merged cells
   - Pull comments from `comments.xml`, footnotes from `footnotes.xml`

3. **Tracked changes**
   - `<w:ins>` = insertion, `<w:del>` = deletion, `<w:rPrChange>` = format change
   - Capture `w:author` and `w:date` attributes
   - Render in Markdown as `{++inserted++}` and `{--deleted--}` (CriticMarkup) or as a structured JSON list

4. **Comments**
   - Link comment text to its anchor range via `<w:commentRangeStart id="N">`
   - Output threaded replies in order; include parent/child relationships

5. **Tables**
   - Output as GitHub-flavored Markdown unless `output_format=json`
   - For merged cells, repeat the value across spanned columns or note merge in JSON

6. **Images**
   - Extract from `word/media/` inside the zip
   - Save to a sibling `media/` directory; reference by relative path in output
   - Optionally pipe through [[read-image]] for alt-text

## Example commands

```bash
# Convert legacy .doc → .docx
libreoffice --headless --convert-to docx input.doc

# Python: quick text + headings
python -c "
from docx import Document
doc = Document('input.docx')
for p in doc.paragraphs:
    style = p.style.name
    prefix = '#' * int(style[-1]) + ' ' if style.startswith('Heading') else ''
    print(prefix + p.text)
"

# Markdown conversion via mammoth (clean output)
python -c "import mammoth; print(mammoth.convert_to_markdown(open('input.docx','rb')).value)"
```

## Output contract

```json
{
  "metadata": {"title": "...", "author": "...", "revision": 12},
  "sections": [
    {"heading": "Introduction", "level": 1, "paragraphs": ["..."]}
  ],
  "tables": [{"rows": [["A","B"],["1","2"]]}],
  "comments": [{"author": "Alice", "date": "...", "anchor": "...", "text": "..."}],
  "tracked_changes": [{"type": "insert", "author": "...", "text": "..."}],
  "footnotes": [{"id": 1, "text": "..."}],
  "images": [{"path": "media/image1.png", "alt": "..."}]
}
```

## Edge cases & failure modes

- **Password-protected** — ask the user for the password; do not attempt to bypass
- **`.doc` (binary)** — convert via LibreOffice; warn if structure is lost
- **Corrupted zip** — `docx` files are zips; attempt `zip -F input.docx --out fixed.docx`
- **Custom styles / templates** — preserve style name in output; do not silently map to defaults
- **SmartArt / OLE objects** — extract as embedded images where possible; otherwise flag as unsupported
- **Very large docs (>500 pages)** — stream by section; warn about runtime
- **Right-to-left or vertical text** — preserve directionality; do not reverse runs

## Related skills

- [[read-image]] — alt-text and OCR for embedded figures
- [[read-pdf]] — when the user has a PDF export of a Word doc
- [[read-xlsx]] — when embedded tables should land in a spreadsheet
