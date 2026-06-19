"""Unit tests for the config-driven PII scanner (pure logic — no DB/network)."""
import asyncio
import types

from server.alerts import detectors, pii
from server.alerts.models import AlertType, Severity


# ── Recognizers + validators ──────────────────────────────────────────
def test_regex_scanner_detects_core_entities():
    s = pii.RegexScanner()
    found = {m.entity for m in s.scan("mail john.doe@acme.com ssn 123-45-6789")}
    assert {"email", "us_ssn"} <= found


def test_credit_card_requires_luhn():
    s = pii.RegexScanner(("credit_card",))
    assert [m.entity for m in s.scan("card 4111 1111 1111 1111")] == ["credit_card"]  # valid Luhn
    assert s.scan("card 4111 1111 1111 1112") == []                                   # bad Luhn


def test_ipv4_octet_range_validated():
    s = pii.RegexScanner(("ip_address",))
    assert [m.entity for m in s.scan("host 10.0.0.5")] == ["ip_address"]
    assert s.scan("ver 10.0.0.999") == []        # 999 > 255 → rejected


def test_aws_access_key_pattern():
    s = pii.RegexScanner(("aws_access_key",))
    assert [m.entity for m in s.scan("key AKIAIOSFODNN7EXAMPLE")] == ["aws_access_key"]


def test_malformed_ssn_not_matched():
    s = pii.RegexScanner(("us_ssn",))
    assert s.scan("not an ssn 999-99-99999") == []


def test_empty_text_is_safe():
    assert pii.RegexScanner().scan("") == []


# ── Active-recognizer config ──────────────────────────────────────────
def test_selected_recognizers_limit_scope():
    s = pii.RegexScanner(("email",))
    assert s.recognizer_names == ["email"]
    assert [m.entity for m in s.scan("a@b.com 123-45-6789")] == ["email"]


def test_unknown_recognizers_fall_back_to_all():
    s = pii.RegexScanner(("nope", "also_bad"))  # all unknown → defaults to built-ins
    assert set(s.recognizer_names) == set(pii._BUILTIN_NAMES)


# ── mask / worst_severity helpers ─────────────────────────────────────
def test_mask_redacts_email_and_generic():
    assert pii.mask("john.doe@acme.com") == "j***@a***"
    assert pii.mask("4111111111111111").startswith("41")
    assert pii.mask("4111111111111111").endswith("11")
    assert pii.mask("abcd") == "***"     # too short → fully masked


def test_worst_severity_ranks_correctly():
    assert pii.worst_severity(["low", "critical", "medium"]) == "critical"
    assert pii.worst_severity([]) == "medium"


# ── Scanner selection + Presidio fallback ─────────────────────────────
def _fake_settings(**kw):
    base = dict(alerts_pii_scanner="regex", alerts_pii_entities=())
    base.update(kw)
    return types.SimpleNamespace(**base)


def test_get_scanner_defaults_to_regex(monkeypatch):
    monkeypatch.setattr(pii, "settings", _fake_settings())
    pii.reset_scanner()
    s = pii.get_scanner()
    assert s.name == "regex"
    assert pii.get_scanner() is s          # cached singleton
    pii.reset_scanner()


def test_presidio_selection_falls_back_to_regex(monkeypatch):
    monkeypatch.setattr(pii, "settings", _fake_settings(alerts_pii_scanner="presidio"))
    pii.reset_scanner()
    # Presidio isn't wired yet → get_scanner must degrade to the regex scanner.
    assert pii.get_scanner().name == "regex"
    pii.reset_scanner()


# ── End-to-end PIIDetector over synthetic graph nodes ─────────────────
def test_pii_detector_emits_enriched_alert(monkeypatch):
    nodes = [
        {"id": "1", "label": "Contact", "description": "email bob@acme.com", "type": "Entity"},
        {"id": "2", "label": "SSN 123-45-6789", "description": "", "type": "Entity"},
    ]

    async def _nodes(_name):
        return nodes

    monkeypatch.setattr(detectors, "_fetch_nodes", _nodes)
    pii.reset_scanner()
    det = detectors.PIIDetector()
    drafts = asyncio.run(det.run(collections=[{"name": "vault", "cognify_status": "succeeded"}]))
    assert len(drafts) == 1
    a = drafts[0]
    assert a.type == AlertType.pii_flag
    assert a.severity == Severity.critical            # SSN outranks email
    assert a.fingerprint == "pii:vault"
    assert a.correlation_id == "em:collection:vault"
    assert a.rca_summary and a.runbook_steps and a.suggested_actions
    labels = {k.label for k in a.key_signals}
    assert {"Email address", "US SSN"} <= labels
    pii.reset_scanner()


def test_pii_detector_disabled_returns_empty(monkeypatch):
    # settings is a frozen dataclass; swap the whole module reference instead.
    monkeypatch.setattr(detectors, "settings", types.SimpleNamespace(alerts_pii_enabled=False))
    det = detectors.PIIDetector()
    out = asyncio.run(det.run(collections=[{"name": "x", "cognify_status": "succeeded"}]))
    assert out == []
