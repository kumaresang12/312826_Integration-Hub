"""Unit tests for policy-scan text extraction (decode + docling hook)."""
from __future__ import annotations

import types

from server.ingest import text_extraction as te


def _settings(**kw):
    base = dict(
        alerts_pii_text_extensions=(
            "txt", "md", "csv", "log", "html", "htm",
        ),
        pii_extraction_backend="docling",
        pii_docling_extensions=("pdf", "docx", "doc"),
        pii_extract_max_chars=50000,
    )
    base.update(kw)
    return types.SimpleNamespace(**base)


def test_decode_text_file(monkeypatch):
    monkeypatch.setattr(te, "settings", _settings())
    result = te.extract_text_for_pii("notes.txt", b"hello bob@acme.com")
    assert result.status == "ok"
    assert result.backend == "decode"
    assert "bob@acme.com" in (result.text or "")


def test_docling_pdf_extract(monkeypatch):
    monkeypatch.setattr(te, "settings", _settings())

    class _Doc:
        def export_to_markdown(self, strict_text=False):
            return "contact bob@acme.com in report"

    class _Result:
        document = _Doc()

    class _Converter:
        def convert(self, path):
            assert path.endswith(".pdf")
            return _Result()

    monkeypatch.setattr(te, "_get_docling_converter", lambda: _Converter())
    result = te.extract_text_for_pii("report.pdf", b"%PDF-1.4 fake")
    assert result.status == "ok"
    assert result.backend == "docling"
    assert "bob@acme.com" in (result.text or "")


def test_docling_empty_returns_empty_status(monkeypatch):
    monkeypatch.setattr(te, "settings", _settings())

    class _Doc:
        def export_to_markdown(self, strict_text=False):
            return "   "

    class _Result:
        document = _Doc()

    class _Converter:
        def convert(self, _path):
            return _Result()

    monkeypatch.setattr(te, "_get_docling_converter", lambda: _Converter())
    result = te.extract_text_for_pii("scan.pdf", b"%PDF")
    assert result.status == "empty"
    assert result.text is None


def test_unsupported_extension_skipped(monkeypatch):
    monkeypatch.setattr(te, "settings", _settings())
    result = te.extract_text_for_pii("binary.exe", b"mail a@b.com")
    assert result.status == "skipped"
    assert result.text is None


def test_is_pii_scannable(monkeypatch):
    monkeypatch.setattr(te, "settings", _settings())
    assert te.is_pii_scannable("a.pdf")
    assert te.is_pii_scannable("a.txt")
    assert not te.is_pii_scannable("tool.exe")
