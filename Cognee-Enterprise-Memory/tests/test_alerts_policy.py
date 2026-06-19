"""Unit tests for the config-driven policy engine (pure logic — no DB/network)."""
import asyncio
import types

from server.alerts import detectors, policy
from server.alerts.models import AlertType, Severity


def _cfg(**kw):
    base = dict(restricted_patterns=("confidential", "secret"), banned_extensions=(), min_trust=0)
    base.update(kw)
    return policy.PolicyConfig(**base)


def _ctx(**kw):
    base = dict(collection="c", cognify_status="succeeded", documents=[], trust=0)
    base.update(kw)
    return policy.PolicyContext(**base)


# ── Individual rules ──────────────────────────────────────────────────
def test_restricted_document_matches_substring():
    eng = policy.RuleEngine(("restricted_document",), _cfg())
    vs = eng.evaluate(_ctx(documents=["Confidential_HR.pdf", "public.txt"]))
    assert [v.document for v in vs] == ["Confidential_HR.pdf"]
    assert vs[0].rule == "restricted_document" and vs[0].severity == "high"


def test_restricted_document_no_patterns_is_noop():
    eng = policy.RuleEngine(("restricted_document",), _cfg(restricted_patterns=()))
    assert eng.evaluate(_ctx(documents=["confidential.pdf"])) == []


def test_banned_filetype_flags_extension():
    eng = policy.RuleEngine(("banned_filetype",), _cfg(banned_extensions=("exe", "xlsx")))
    vs = eng.evaluate(_ctx(documents=["roster.xlsx", "ok.pdf", "tool.EXE"]))
    assert sorted(v.document for v in vs) == ["roster.xlsx", "tool.EXE"]
    assert all(v.severity == "critical" for v in vs)


def test_banned_filetype_empty_denylist_is_noop():
    eng = policy.RuleEngine(("banned_filetype",), _cfg(banned_extensions=()))
    assert eng.evaluate(_ctx(documents=["x.exe"])) == []


def test_low_trust_fires_below_threshold():
    eng = policy.RuleEngine(("low_trust",), _cfg(min_trust=70))
    assert eng.evaluate(_ctx(trust=55))[0].rule == "low_trust"
    assert eng.evaluate(_ctx(trust=85)) == []          # above threshold → clean


def test_low_trust_disabled_when_threshold_zero():
    eng = policy.RuleEngine(("low_trust",), _cfg(min_trust=0))
    assert eng.evaluate(_ctx(trust=1)) == []


def test_low_trust_requires_succeeded_build():
    eng = policy.RuleEngine(("low_trust",), _cfg(min_trust=70))
    assert eng.evaluate(_ctx(cognify_status="pending", trust=10)) == []


# ── Active-rule config ────────────────────────────────────────────────
def test_selected_rules_limit_scope():
    eng = policy.RuleEngine(("restricted_document",), _cfg(banned_extensions=("exe",)))
    assert eng.rule_names == ["restricted_document"]
    # banned_filetype is not active → an .exe is not flagged.
    assert eng.evaluate(_ctx(documents=["x.exe", "confidential.pdf"]))[0].rule == "restricted_document"


def test_unknown_rules_fall_back_to_all():
    eng = policy.RuleEngine(("bogus",), _cfg())
    assert set(eng.rule_names) == set(policy._BUILTIN_NAMES)


def test_worst_severity_ranks_correctly():
    assert policy.worst_severity(["low", "high", "medium"]) == "high"
    assert policy.worst_severity([]) == "medium"


# ── Engine selection + external fallback ──────────────────────────────
def _fake_settings(**kw):
    base = dict(
        alerts_policy_engine="rules", alerts_policy_rules=(),
        alerts_policy_restricted_patterns=("confidential",),
        alerts_policy_banned_extensions=(), alerts_policy_min_trust=0,
    )
    base.update(kw)
    return types.SimpleNamespace(**base)


def test_get_engine_defaults_to_rules(monkeypatch):
    monkeypatch.setattr(policy, "settings", _fake_settings())
    policy.reset_engine()
    eng = policy.get_engine()
    assert eng.name == "rules"
    assert policy.get_engine() is eng          # cached singleton
    policy.reset_engine()


def test_external_selection_falls_back_to_rules(monkeypatch):
    monkeypatch.setattr(policy, "settings", _fake_settings(alerts_policy_engine="external"))
    policy.reset_engine()
    assert policy.get_engine().name == "rules"   # external not wired → degrade
    policy.reset_engine()


# ── End-to-end PolicyDetector over synthetic graph nodes ──────────────
def test_policy_detector_emits_enriched_alert(monkeypatch):
    nodes = [
        {"id": "d1", "label": "doc", "type": "TextDocument", "file_path": "/x/Confidential_SOP.pdf"},
        {"id": "d2", "label": "doc", "type": "TextDocument", "file_path": "/x/public.pdf"},
    ]

    async def _nodes(_name):
        return nodes

    monkeypatch.setattr(detectors, "_fetch_nodes", _nodes)
    policy.reset_engine()
    det = detectors.PolicyDetector()
    drafts = asyncio.run(det.run(collections=[{"name": "gxp", "cognify_status": "succeeded"}]))
    rules = {d.detector_rule for d in drafts}
    assert "policy.restricted_document" in rules
    a = next(d for d in drafts if d.detector_rule == "policy.restricted_document")
    assert a.type == AlertType.policy
    assert a.severity == Severity.high
    assert a.fingerprint == "policy:gxp:restricted_document"
    assert a.correlation_id == "em:collection:gxp"
    assert a.document == "confidential_sop.pdf"
    assert a.rca_summary and a.runbook_steps and a.suggested_actions
    policy.reset_engine()


def test_policy_detector_disabled_returns_empty(monkeypatch):
    monkeypatch.setattr(detectors, "settings", types.SimpleNamespace(alerts_policy_enabled=False))
    det = detectors.PolicyDetector()
    out = asyncio.run(det.run(collections=[{"name": "x", "cognify_status": "succeeded"}]))
    assert out == []
