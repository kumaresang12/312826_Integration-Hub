"""Plain-text extraction for policy / PII scanning (raw phase).

Text-like files are decoded directly. Binary and office formats are converted
via Docling when ``EM_PII_EXTRACTION_BACKEND=docling`` (default). Extracted
text is sent to the Common Policy Engine as ``documents[].text_preview``.
"""
from __future__ import annotations

import logging
import os
import tempfile
import threading
from dataclasses import dataclass
from typing import Literal

from ..config import settings

logger = logging.getLogger(__name__)

ExtractionStatus = Literal["ok", "empty", "failed", "skipped"]

_TEXT_DECODE_EXTENSIONS = frozenset(
    e.strip().lower().lstrip(".")
    for e in settings.alerts_pii_text_extensions
)

_converter_lock = threading.Lock()
_converter: object | None = None


@dataclass(frozen=True)
class TextExtractionResult:
    text: str | None
    status: ExtractionStatus
    backend: str = ""


def _extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""


def _truncate(text: str | None) -> str | None:
    if text is None:
        return None
    limit = max(1000, int(settings.pii_extract_max_chars))
    stripped = text.strip()
    if not stripped:
        return None
    return stripped[:limit]


def _decode_bytes(content: bytes) -> str | None:
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return (content or b"").decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return (content or b"").decode("utf-8", errors="ignore")


def _docling_extensions() -> frozenset[str]:
    return frozenset(
        e.strip().lower().lstrip(".")
        for e in settings.pii_docling_extensions
    )


def is_pii_scannable(filename: str) -> bool:
    """True when this file type can be turned into text for raw PII scan."""
    ext = _extension(filename)
    if not ext:
        return True
    if ext in _TEXT_DECODE_EXTENSIONS:
        return True
    if settings.pii_extraction_backend == "docling" and ext in _docling_extensions():
        return True
    return False


def _get_docling_converter():
    global _converter
    with _converter_lock:
        if _converter is None:
            from docling.datamodel.base_models import InputFormat  # type: ignore
            from docling.datamodel.pipeline_options import PdfPipelineOptions  # type: ignore
            from docling.document_converter import (  # type: ignore
                DocumentConverter,
                PdfFormatOption,
            )
            from docling.backend.pypdfium2_backend import (  # type: ignore
                PyPdfiumDocumentBackend,
            )

            pdf_options = PdfPipelineOptions()
            pdf_options.do_ocr = settings.pii_docling_ocr
            pdf_options.do_table_structure = settings.pii_docling_table_structure

            _converter = DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(
                        pipeline_options=pdf_options,
                        backend=PyPdfiumDocumentBackend,
                    ),
                }
            )
        return _converter


def _extract_pdf_text_layer(content: bytes) -> str | None:
    """Lightweight PDF text-layer read — no OCR, no model downloads."""
    try:
        import io

        import pypdfium2 as pdfium  # type: ignore
    except ImportError:
        return None
    try:
        pdf = pdfium.PdfDocument(io.BytesIO(content or b""))
        parts: list[str] = []
        for page_index in range(len(pdf)):
            page = pdf[page_index]
            textpage = page.get_textpage()
            chunk = (textpage.get_text_bounded() or "").strip()
            if chunk:
                parts.append(chunk)
        return "\n\n".join(parts) if parts else None
    except Exception as exc:  # noqa: BLE001
        logger.debug("pypdfium text fallback failed: %s", exc)
        return None


def _extract_with_docling(filename: str, content: bytes, ext: str) -> TextExtractionResult:
    path: str | None = None
    try:
        converter = _get_docling_converter()
        suffix = f".{ext}" if ext else ""
        fd, path = tempfile.mkstemp(suffix=suffix, prefix="em_pii_")
        with os.fdopen(fd, "wb") as fh:
            fh.write(content or b"")
        result = converter.convert(path)
        doc = result.document
        text = doc.export_to_markdown(strict_text=True)
        preview = _truncate(text)
        if preview:
            return TextExtractionResult(preview, "ok", "docling")
        return TextExtractionResult(None, "empty", "docling")
    except ImportError:
        logger.warning(
            "docling not installed; cannot extract text from %s — pip install docling",
            filename,
        )
        return TextExtractionResult(None, "failed", "docling")
    except Exception as exc:  # noqa: BLE001 — conversion is best-effort
        logger.warning("docling extraction failed for %s: %s", filename, exc)
        if ext == "pdf" and settings.pii_pdf_text_fallback:
            fallback = _truncate(_extract_pdf_text_layer(content))
            if fallback:
                logger.info(
                    "using pypdfium text-layer fallback for %s after docling failure",
                    filename,
                )
                return TextExtractionResult(fallback, "ok", "pypdfium")
        return TextExtractionResult(None, "failed", "docling")
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass


def extract_text_for_pii(filename: str, content: bytes) -> TextExtractionResult:
    """Extract plain text from upload/draft bytes for CPE ``text_preview``."""
    ext = _extension(filename)
    backend = settings.pii_extraction_backend.strip().lower()

    if ext in _TEXT_DECODE_EXTENSIONS or not ext:
        try:
            decoded = _decode_bytes(content or b"")
        except Exception:  # noqa: BLE001
            return TextExtractionResult(None, "failed", "decode")
        preview = _truncate(decoded)
        if preview:
            return TextExtractionResult(preview, "ok", "decode")
        return TextExtractionResult(None, "empty", "decode")

    if backend != "docling":
        return TextExtractionResult(None, "skipped", backend or "off")

    if ext not in _docling_extensions():
        return TextExtractionResult(None, "skipped", "docling")

    return _extract_with_docling(filename, content, ext)


def text_preview_for_scan(filename: str, content: bytes) -> tuple[str | None, ExtractionStatus]:
    """Convenience wrapper returning (preview, status) for scan payloads."""
    result = extract_text_for_pii(filename, content)
    return result.text, result.status
