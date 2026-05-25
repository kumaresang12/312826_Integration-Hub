---
name: pptx_reader
description: Extract slides, speaker notes, embedded data, charts, tables, and images from PowerPoint decks (.pptx, .ppt). Use when the user supplies a presentation and wants slide-by-slide content, transcripts of speaker notes, data backing charts, or a Markdown digest of the deck.
---

# read-pptx

Pull structured content out of PowerPoint presentations: slide titles, body text, speaker notes, embedded tables, chart data, images, and slide layout metadata.

## When to use

Invoke this skill when:
- The user provides a `.pptx`, `.pptm`, or legacy `.ppt` file
- The user asks to "summarize", "outline", "extract notes from", or "convert" a deck
- A workflow needs structured slide content (titles, bullets, notes) as Markdown or JSON
- Compliance / review tasks need every speaker note and embedded data table

## Inputs

- **file_path** (required): absolute path to a `.pptx`/`.ppt`
- **slides** (optional): range like `"1-5"`, `"3,7,9"`, `"10-"`. Default = all.
- **mode** (optional): `outline` (default — titles + bullets), `notes`, `tables`, `charts`, `images`, `all`
- **output_format** (optional): `markdown` (default), `json`, `plaintext`

## Extraction targets

1. **Slide title** and **layout name** (Title Slide, Two Content, Section Header, etc.)
2. **Body text** — bullet points with indent levels preserved
3. **Speaker notes** — the per-slide notes pane
4. **Tables** — full row/column structure
5. **Charts** — chart type plus underlying data series (from `chart.xml`)
6. **Images** — extract to disk; produce alt-text via [[read-image]]
7. **Shapes & text boxes** — including grouped shapes; preserve z-order
8. **Hyperlinks** — URL and anchor text
9. **Slide master / theme** — color palette, font family (useful for re-branding)
10. **Animations & transitions** — type and trigger (optional, mode=`all`)
11. **Embedded media** — videos, audio (extract path; pipe video to [[read-video]] / audio to [[read-audio]])
12. **Document metadata** — author, last modified, slide count, revision

## Workflow

1. **Pick the parser**
   - `.pptx`: use `python-pptx`
   - `.ppt` (legacy binary): convert with `libreoffice --headless --convert-to pptx`, then process
   - Chart data lives in `ppt/embeddings/*.xlsx` — extract as separate spreadsheets ([[read-xlsx]])

2. **Walk slides in order**
   - For each `slide`, read `slide.shapes` → classify into title placeholder, body placeholder, table, chart, picture, group, text box
   - Use `placeholder.placeholder_format.type` to identify title vs. content
   - For groups, recurse into `shape.shapes`

3. **Speaker notes**
   - `slide.notes_slide.notes_text_frame.text` — strip the auto-included slide number

4. **Tables**
   - Output as Markdown tables or JSON rows
   - Preserve merged cells (`cell.is_merge_origin` / `cell.span_height`)

5. **Charts**
   - Read `shape.chart.chart_type` (BAR_CLUSTERED, LINE, PIE, etc.)
   - Extract series via `chart.series` → `series.values` + `chart.plots[0].categories`
   - For complex charts, fall back to embedded `.xlsx` in `ppt/embeddings/`

6. **Images**
   - `shape.image.blob` → save to `media/slide_<N>_<idx>.<ext>`
   - Pipe through [[read-image]] for alt-text where useful

7. **Reading order**
   - PowerPoint shapes have no semantic order — sort by `top` then `left` coordinates within a slide
   - Respect placeholder type for known semantic ordering (title first, then content)

## Example commands

```bash
# Convert legacy .ppt
libreoffice --headless --convert-to pptx input.ppt

# Python: outline + notes
python -c "
from pptx import Presentation
prs = Presentation('input.pptx')
for i, slide in enumerate(prs.slides, 1):
    title = slide.shapes.title.text if slide.shapes.title else '(no title)'
    print(f'## Slide {i}: {title}')
    for shape in slide.shapes:
        if shape.has_text_frame and shape != slide.shapes.title:
            for para in shape.text_frame.paragraphs:
                print('  ' * para.level + '- ' + para.text)
    if slide.has_notes_slide:
        print('Notes:', slide.notes_slide.notes_text_frame.text)
"
```

## Output contract

```json
{
  "metadata": {"title": "...", "author": "...", "slide_count": 24},
  "slides": [
    {
      "index": 1,
      "title": "Q4 Results",
      "layout": "Title Slide",
      "bullets": [{"text": "Revenue up 12%", "level": 0}],
      "notes": "Emphasize YoY growth",
      "tables": [{"rows": [["A","B"]]}],
      "charts": [{"type": "BAR_CLUSTERED", "series": [...]}],
      "images": [{"path": "media/slide_1_0.png", "alt": "..."}]
    }
  ]
}
```

## Edge cases & failure modes

- **Password-protected** — ask the user for the password
- **`.ppt` legacy binary** — convert via LibreOffice; warn that some animations/SmartArt may be lost
- **SmartArt** — extract as image; structural data lives in `diagrams/` XML (parse if mode=`all`)
- **Embedded Excel/Word** — extract from `ppt/embeddings/`; route through [[read-xlsx]] or [[read-docx]]
- **Equations** — extract as image fallback; mark `[equation]`
- **Very large decks (>200 slides)** — stream slide-by-slide; warn about runtime
- **Custom fonts** — record font name in style; do not substitute silently

## Related skills

- [[read-image]] — alt-text and OCR for slide images, diagrams, screenshots
- [[read-xlsx]] — chart-backing data and embedded spreadsheets
- [[read-video]] / [[read-audio]] — embedded media on slides
- [[read-pdf]] — when the deck was exported to PDF
