"""Unit tests for the pre-cognify ingest guard (pure logic — no DB/network)."""
import asyncio
import types

from server.alerts import ingest_guard as guard
from server.alerts import pii, policy
from server.alerts.models import AlertType, Severity


def _fake_settings(**kw):
    base = dict(
        alerts_enabled=True,
        alerts_scan_on_upload=True,
        alerts_upload_policy_action="block_alert",
        alerts_upload_pii_action="alert",
        alerts_pii_text_extensions=("txt", "md", "csv", "log"),
        policy_engine_enabled=False,
        policy_engine_fail_closed=True,
        default_tenant_id="em_tenant_1",
    )
    base.update(kw)
    return types.SimpleNamespace(**base)


def _use_settings(monkeypatch, **kw):
    """Point guard + engines at the same fake settings; reset cached engines."""
    s = _fake_settings(**kw)
    monkeypatch.setattr(guard, "settings", s)
    # The engines read their own module-level settings for selection knobs.
    monkeypatch.setattr(policy, "settings", types.SimpleNamespace(
        alerts_policy_engine="rules", alerts_policy_rules=(),
        alerts_policy_restricted_patterns=("confidential", "secret"),
        alerts_policy_banned_extensions=("exe", "zip"),
        alerts_policy_min_trust=0,
    ))
    monkeypatch.setattr(pii, "settings", types.SimpleNamespace(
        alerts_pii_scanner="regex", alerts_pii_entities=(),
    ))
    policy.reset_engine()
    pii.reset_scanner()


def _txt(name, body=""):
    return (name, body.encode("utf-8"), "text/plain")


def _scan(collection, files, **kw):
    return asyncio.run(guard.scan_upload(collection, files, **kw))


# ── helpers ───────────────────────────────────────────────────────────
def test_norm_action_validates():
    assert guard._norm_action("BLOCK_ALERT") == "block_alert"
    assert guard._norm_action("nonsense") == "alert"


def test_is_text_like(monkeypatch):
    _use_settings(monkeypatch)
    from server.ingest import text_extraction as te

    monkeypatch.setattr(te, "settings", types.SimpleNamespace(
        alerts_pii_text_extensions=("txt", "md", "csv", "log"),
        pii_extraction_backend="docling",
        pii_docling_extensions=("pdf", "docx"),
        pii_extract_max_chars=50000,
    ))
    assert guard._is_text_like("notes.TXT")
    assert guard._is_text_like("scan.pdf")
    assert not guard._is_text_like("tool.exe")
    assert guard._is_text_like("noext")


def test_decode_handles_binary():
    assert guard._decode(b"\xff\xfe\x00bad") == ""


# ── governance (filename) at upload ───────────────────────────────────
def test_banned_filetype_blocks_and_alerts(monkeypatch):
    _use_settings(monkeypatch)  # policy action = block_alert
    scan = _scan("c", [_txt("notes.txt", "clean"), ("tool.exe", b"x", "application/octet-stream")])
    assert scan.blocked is True
    assert any("tool.exe" in d for d in scan.block_detail)
    pol = [a for a in scan.alerts if a.type == AlertType.policy]
    assert any(a.detector_rule == "policy.banned_filetype" and a.severity == Severity.critical for a in pol)


def test_restricted_document_flagged(monkeypatch):
    _use_settings(monkeypatch)
    scan = _scan("c", [_txt("Confidential_plan.txt", "ok")])
    pol = [a for a in scan.alerts if a.detector_rule == "policy.restricted_document"]
    assert len(pol) == 1
    assert pol[0].document == "confidential_plan.txt"
    assert scan.blocked is True              # block_alert default


def test_policy_action_alert_only_does_not_block(monkeypatch):
    _use_settings(monkeypatch, alerts_upload_policy_action="alert")
    scan = _scan("c", [("tool.exe", b"x", "application/octet-stream")])
    assert scan.blocked is False
    assert len(scan.alerts) == 1


def test_policy_action_off_skips(monkeypatch):
    _use_settings(monkeypatch, alerts_upload_policy_action="off", alerts_upload_pii_action="off")
    scan = _scan("c", [("tool.exe", b"x", "application/octet-stream")])
    assert scan.blocked is False and scan.alerts == []


# ── PII (raw text) at upload ──────────────────────────────────────────
def test_pii_alerts_but_does_not_block_by_default(monkeypatch):
    _use_settings(monkeypatch)  # pii action = alert
    body = "email bob@acme.com ssn 123-45-6789"
    scan = _scan("c", [_txt("data.txt", body)])
    pii_alerts = [a for a in scan.alerts if a.type == AlertType.pii_flag]
    assert len(pii_alerts) == 1
    assert scan.blocked is False                       # allow + alert
    a = pii_alerts[0]
    assert a.severity == Severity.critical             # SSN present
    assert a.fingerprint == "pii:upload:c:data.txt"
    assert a.document == "data.txt"


def test_pii_block_action_blocks(monkeypatch):
    _use_settings(monkeypatch, alerts_upload_pii_action="block_alert")
    scan = _scan("c", [_txt("data.txt", "mail a@b.com")])
    assert scan.blocked is True
    assert any("data.txt" in d for d in scan.block_detail)


def test_pii_skips_unsupported_binary(monkeypatch):
    _use_settings(monkeypatch, pii_extraction_backend="off")
    from server.ingest import text_extraction as te

    monkeypatch.setattr(te, "settings", types.SimpleNamespace(
        alerts_pii_text_extensions=("txt", "md", "csv", "log"),
        pii_extraction_backend="off",
        pii_docling_extensions=("pdf", "docx"),
        pii_extract_max_chars=50000,
    ))
    # .exe is not text-like and not a docling extension → not scanned
    scan = _scan("c", [("tool.exe", b"mail a@b.com", "application/octet-stream")])
    assert [a for a in scan.alerts if a.type == AlertType.pii_flag] == []


def test_pii_scans_pdf_when_docling_extracts(monkeypatch):
    _use_settings(monkeypatch)
    from server.ingest import text_extraction as te

    monkeypatch.setattr(te, "settings", types.SimpleNamespace(
        alerts_pii_text_extensions=("txt", "md", "csv", "log"),
        pii_extraction_backend="docling",
        pii_docling_extensions=("pdf",),
        pii_extract_max_chars=50000,
    ))

    def _fake_extract(filename, content):
        if filename.endswith(".pdf"):
            return te.TextExtractionResult("mail a@b.com", "ok", "docling")
        return te.TextExtractionResult(None, "skipped", "")

    monkeypatch.setattr(guard, "extract_text_for_pii", _fake_extract)
    scan = _scan("c", [("doc.pdf", b"%PDF", "application/pdf")])
    pii_alerts = [a for a in scan.alerts if a.type == AlertType.pii_flag]
    assert len(pii_alerts) == 1
    assert pii_alerts[0].document == "doc.pdf"


def test_disabled_returns_empty(monkeypatch):
    _use_settings(monkeypatch, alerts_scan_on_upload=False)
    scan = _scan("c", [_txt("data.txt", "a@b.com"), ("x.exe", b"x", "application/octet-stream")])
    assert scan.blocked is False and scan.alerts == []


def test_clean_upload_is_silent(monkeypatch):
    _use_settings(monkeypatch)
    scan = _scan("c", [_txt("readme.txt", "nothing sensitive here")])
    assert scan.blocked is False and scan.alerts == []
