---
name: image_reader
description: OCR plus visual understanding of images — screenshots, scanned documents, photos, diagrams, charts, whiteboards, UI mocks. Extract text, identify structure (tables, forms), describe content, and produce alt-text. Use when the user provides .png/.jpg/.heic/.tiff/.webp/.gif or a screenshot URL.
---

# read-image

Combine OCR with multimodal visual understanding to extract meaning from images. Covers two distinct needs: (a) text recovery from documents/screenshots, (b) semantic description of photos, diagrams, charts, and UI.

## When to use

Invoke this skill when:
- The user provides any image file (`.png`, `.jpg`, `.jpeg`, `.heic`, `.tiff`, `.bmp`, `.webp`, `.gif`)
- The user asks to "OCR", "read", "transcribe", "describe", or "alt-text" an image
- A scanned PDF page needs OCR ([[read-pdf]] delegates here)
- A workflow needs to understand a chart, diagram, screenshot, or whiteboard photo

## Inputs

- **file_path** (required): absolute path to an image file, OR URL
- **mode** (optional): `auto` (default — detect text-heavy vs scene), `ocr`, `describe`, `table`, `form`, `chart`, `diagram`, `ui`
- **language** (optional): ISO 639 code for OCR (default = auto-detect)
- **output_format** (optional): `markdown` (default), `json`, `plaintext`, `hocr` (OCR with bounding boxes)

## Extraction targets

1. **Plain text via OCR** — words + line + paragraph structure
2. **Tables** — detect ruled / unruled tables and reconstruct rows/columns
3. **Forms** — field labels paired with filled values
4. **Reading order** — multi-column layouts sorted correctly
5. **Bounding boxes** — per-word / per-line coordinates (mode=`ocr` with hocr output)
6. **Confidence scores** — per-word OCR confidence; flag low-confidence regions
7. **Semantic description** — what's in the image (scene, objects, people, text overlays)
8. **Charts** — type, axes, series, approximate values
9. **Diagrams** — nodes, edges, labels (flowcharts, architecture diagrams, mindmaps)
10. **UI screenshots** — components, hierarchy, text, suggested selectors
11. **Handwriting** — best-effort transcription with confidence flags
12. **Metadata (EXIF)** — camera, timestamp, GPS (surface only if user asks)

## Workflow

1. **Inspect the image first**
   - Read EXIF orientation; auto-rotate if needed
   - Detect dominant content: text-heavy (white/light background, dense glyphs) → OCR path; scene/photo → multimodal describe path; chart/diagram → structured-extraction path

2. **OCR path**
   - Preprocess: greyscale → denoise → deskew → adaptive threshold (e.g. via `opencv`)
   - For screenshots (already crisp), skip aggressive preprocessing
   - Engines, in order of preference:
     - `tesseract` (with `--psm` mode matching layout: 6 for block, 4 for column, 11 for sparse)
     - Cloud OCR (AWS Textract, Google Vision, Azure Read) — better for tables/forms
     - Multimodal LLM vision for handwriting or fancy layouts
   - Always emit per-word confidence; flag regions where mean confidence < 70%

3. **Tables (mode=`table` or auto-detected)**
   - Use line detection (Hough transform) to find ruling lines
   - For ruleless tables, cluster x-coordinates of OCR tokens to infer columns
   - Validate consistent column count; otherwise surface as ragged

4. **Forms (mode=`form`)**
   - Detect label:value pairs by horizontal proximity and colon/underline cues
   - Use Textract `AnalyzeDocument` (FORMS feature) when available

5. **Describe path (mode=`describe` or scene auto-detected)**
   - Use multimodal model to produce: one-sentence summary, structured object list, action/context, any text overlays read verbatim
   - Be specific: count objects, name colors, identify text labels
   - Avoid hallucinating identities of private individuals; describe instead

6. **Charts (mode=`chart`)**
   - Identify chart type (bar, line, pie, scatter, heatmap)
   - Read axis labels + units + tick values
   - Estimate data values; mark as approximate
   - Reconstruct as JSON `{type, x_axis, y_axis, series: [{name, values}]}`

7. **Diagrams (mode=`diagram`)**
   - Extract nodes (boxes/circles) with labels and edges (arrows) with optional labels
   - Output as DOT / Mermaid / JSON adjacency list

8. **UI screenshots (mode=`ui`)**
   - Identify components (button, input, list, modal, nav)
   - Preserve hierarchy and text content
   - Note interactive affordances (highlighted, disabled, focused)

9. **Handwriting**
   - Tesseract handles printed text only; use a cloud handwriting model or multimodal LLM
   - Mark low-confidence words with `[?]`

## Example commands

```bash
# Tesseract: plain OCR
tesseract input.png - --psm 6

# Tesseract: hocr with bboxes
tesseract input.png output --psm 6 hocr

# Preprocess for noisy scans (Python)
python -c "
import cv2
img = cv2.imread('input.png', cv2.IMREAD_GRAYSCALE)
img = cv2.fastNlMeansDenoising(img, h=10)
img = cv2.adaptiveThreshold(img,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,2)
cv2.imwrite('cleaned.png', img)
"

# HEIC → JPEG (macOS)
sips -s format jpeg input.heic --out input.jpg
```

## Output contract

```json
{
  "mode": "ocr",
  "language": "en",
  "text": "Full reading-order text...",
  "blocks": [
    {"text": "...", "bbox": [x,y,w,h], "confidence": 0.94, "type": "paragraph"}
  ],
  "tables": [{"rows": [["A","B"],["1","2"]], "bbox": [...]}],
  "forms": [{"label": "Name", "value": "Jane"}],
  "description": "Whiteboard photo showing a 3-stage flow diagram",
  "objects": ["whiteboard", "marker"],
  "chart": {"type": "bar", "x_axis": "Quarter", "series": [...]},
  "warnings": ["low confidence in region [120,440,300,40]"]
}
```

## Edge cases & failure modes

- **HEIC / HEIF (iPhone)** — convert to JPEG/PNG first (`sips`, `pillow-heif`, or `imagemagick`)
- **Animated GIFs** — extract first frame OR run per-frame and dedupe; for full motion route to [[read-video]]
- **Very high resolution (>10MP)** — downscale to ~3000px on long edge before OCR (faster, similar accuracy)
- **Rotated / upside-down** — detect with `tesseract --psm 0` (OSD) and rotate before OCR
- **Multi-language text** — pass multiple `-l eng+jpn+ara` to Tesseract
- **Mixed script in handwriting** — flag low confidence; surface to user for verification
- **Screenshots with redactions** — preserve black bars as `[REDACTED]` markers
- **Sensitive content (IDs, faces, plates)** — never enrich with identity claims; describe demographically only if asked, otherwise just "a person"
- **Empty image / OCR returns nothing** — surface explicitly; don't fabricate text

## Related skills

- [[read-pdf]] — calls back here for scanned PDF pages
- [[read-video]] — frame extraction for video understanding
- [[read-docx]] / [[read-pptx]] — alt-text for embedded images
- [[read-webpage]] — screenshot-based scraping
