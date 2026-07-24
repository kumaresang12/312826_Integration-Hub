#!/usr/bin/env python3
"""Tests for Context Builder config loading from the DB vs the JSON file.

Covers the RDS migration work that moved ``context_builder_config.json`` into
the ``ih_context_builder_configs`` + ``ih_context_builder_sources`` tables while
retaining the JSON file as the ``MOCK_CONFIG=true`` source.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

# The context_builder_service module uses top-level imports (``from models...``,
# ``from tenantconfig...``), so the inner package dir must be on sys.path.
_INNER_SRC = Path(__file__).resolve().parents[1] / "src" / "reinvention_ai_integration_hub"
if str(_INNER_SRC) not in sys.path:
    sys.path.insert(0, str(_INNER_SRC))

from services import context_builder_service as cbs  # noqa: E402


class _FakeQuery:
    """Minimal SQLAlchemy query stub returning canned settings/source rows."""

    def __init__(self, settings, sources):
        self._settings = settings
        self._sources = sources

    def filter(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def one_or_none(self):
        return self._settings

    def all(self):
        return self._sources


class _FakeSession:
    def __init__(self, settings, sources):
        self._settings = settings
        self._sources = sources
        self.closed = False

    def query(self, *args, **kwargs):
        return _FakeQuery(self._settings, self._sources)

    def close(self):
        self.closed = True


def _patch_session(monkeypatch, settings, sources):
    """Patch tenantconfig.database.SessionLocal to yield a fake session."""
    import tenantconfig.database as dbmod

    session = _FakeSession(settings, sources)
    monkeypatch.setattr(dbmod, "SessionLocal", lambda: session)
    return session


def test_load_config_from_db_assembles_config(monkeypatch):
    settings = SimpleNamespace(
        enabled=True,
        retrieval_strategy="priority",
        max_context_chars=50000,
        fallback_to_llm_only=True,
        retrieval_triggers={
            "indicative_journey": True,
            "context_gathering": False,
            "refined_journey": True,
            "replan": False,
        },
        project_context={
            "enabled": True,
            "enterprise_memory": {
                "base_url": "https://em.example",
                "tenant_id": "emtenant1",
                "classification_context": "sop",
            },
        },
        chat_context=None,
    )
    sources = [
        SimpleNamespace(
            name="sap_delivery",
            enabled=True,
            ask_mode=True,
            priority=1,
            requires_synthesis=False,
            event_source="SAP",
            applicable_phases=None,
            enterprise_memory={
                "base_url": "https://em.example",
                "tenant_id": "emtenant1",
                "classification_context": "mmd",
                "similarity_percentage": 15,
            },
        ),
        SimpleNamespace(
            name="method1",
            enabled=True,
            ask_mode=False,
            priority=2,
            requires_synthesis=True,
            event_source=None,
            applicable_phases=["indicative_journey", "refined_journey"],
            enterprise_memory={
                "base_url": "https://em.example",
                "tenant_id": "emtenant1",
                "classification_context": "method1",
                "similarity_percentage": 30,
            },
        ),
    ]
    session = _patch_session(monkeypatch, settings, sources)

    config = cbs._load_config_from_db("ihtenant1")

    assert config.enabled is True
    assert config.retrieval_strategy.value == "priority"
    assert config.max_context_chars == 50000
    # Sources preserved in priority order as returned by the query.
    assert [s.name for s in config.context_sources] == ["sap_delivery", "method1"]
    # Alias fields round-trip correctly.
    sap = config.context_sources[0]
    assert sap.ask_mode is True
    assert sap.event_source == "SAP"
    method1 = config.context_sources[1]
    assert method1.requires_synthesis is True
    # Project context assembled from settings row.
    assert config.project_context.enabled is True
    # Session was closed.
    assert session.closed is True


def test_load_config_from_db_interpolates_env(monkeypatch):
    monkeypatch.setenv("CB_TEST_BASE_URL", "https://resolved.example")
    settings = SimpleNamespace(
        enabled=True,
        retrieval_strategy="priority",
        max_context_chars=30000,
        fallback_to_llm_only=True,
        retrieval_triggers=None,
        project_context=None,
        chat_context=None,
    )
    sources = [
        SimpleNamespace(
            name="method1",
            enabled=True,
            ask_mode=False,
            priority=1,
            requires_synthesis=False,
            event_source=None,
            applicable_phases=None,
            enterprise_memory={
                "base_url": "${CB_TEST_BASE_URL}",
                "tenant_id": "emtenant1",
                "classification_context": "method1",
            },
        ),
    ]
    _patch_session(monkeypatch, settings, sources)

    config = cbs._load_config_from_db("ihtenant1")

    assert (
        config.context_sources[0].enterprise_memory.base_url
        == "https://resolved.example"
    )


def test_load_config_from_db_missing_tenant_returns_defaults(monkeypatch):
    _patch_session(monkeypatch, settings=None, sources=[])

    config = cbs._load_config_from_db("does-not-exist")

    # Falls back to defaults (no sources).
    assert config.context_sources == []


def test_loader_branches_on_mock_mode(monkeypatch):
    called = {"file": False, "db": None}

    def _fake_file():
        called["file"] = True
        return "FILE"

    def _fake_db(tenant_id):
        called["db"] = tenant_id
        return "DB"

    monkeypatch.setattr(cbs, "_load_config_from_file", _fake_file)
    monkeypatch.setattr(cbs, "_load_config_from_db", _fake_db)

    monkeypatch.setattr(cbs, "_MOCK_MODE", True)
    assert cbs.load_context_builder_config() == "FILE"
    assert called["file"] is True

    called["file"] = False
    monkeypatch.setattr(cbs, "_MOCK_MODE", False)
    monkeypatch.setattr(cbs, "_DEFAULT_TENANT_ID", "ihtenant1")
    assert cbs.load_context_builder_config() == "DB"
    assert called["db"] == "ihtenant1"
    assert called["file"] is False


def test_loader_db_mode_uses_explicit_tenant(monkeypatch):
    seen = {}

    monkeypatch.setattr(cbs, "_MOCK_MODE", False)
    monkeypatch.setattr(
        cbs, "_load_config_from_db", lambda tenant_id: seen.setdefault("t", tenant_id)
    )
    cbs.load_context_builder_config("othertenant")
    assert seen["t"] == "othertenant"


def test_db_loads_declarative_descriptor_columns(monkeypatch):
    """auth_config/request_config/response_config columns become a declarative source."""
    settings = SimpleNamespace(
        enabled=True,
        retrieval_strategy="priority",
        max_context_chars=30000,
        fallback_to_llm_only=True,
        retrieval_triggers=None,
        project_context=None,
        chat_context=None,
    )
    sources = [
        SimpleNamespace(
            name="genwizard",
            enabled=True,
            ask_mode=True,
            priority=1,
            requires_synthesis=False,
            event_source="GENWIZARD",
            applicable_phases=None,
            enterprise_memory={
                "base_url": "https://gw.example",
                "tenant_id": "emtenant1",
                "classification_context": "ticket_data",
            },
            auth_config={
                "type": "credential_token",
                "token_url": "https://gw.example/auth",
                "body": {"username": "${env:GENWIZ_USERNAME}", "password": "${env:GENWIZ_PASSWORD}"},
                "token_path": "token",
                "inject_header": "apiToken",
                "inject_template": "{token}",
            },
            request_config={
                "method": "POST",
                "body": {"question": "{search_query}", "index": "{classification_context}"},
            },
            response_config={
                "results_path": "result",
                "item": {"text": {"paths": ["$"]}},
            },
        ),
    ]
    _patch_session(monkeypatch, settings, sources)

    config = cbs._load_config_from_db("ihtenant1")
    src = config.context_sources[0]

    assert src.is_declarative is True
    assert src.auth.type == "credential_token"
    assert src.request.body["index"] == "{classification_context}"
    assert src.response.results_path == "result"
    # Secret markers are NOT resolved at load time (colon form escapes the ${VAR} regex).
    assert src.auth.body["username"] == "${env:GENWIZ_USERNAME}"


def test_db_source_without_descriptor_columns_is_legacy(monkeypatch):
    """A source lacking the new columns stays non-declarative (legacy path)."""
    settings = SimpleNamespace(
        enabled=True,
        retrieval_strategy="priority",
        max_context_chars=30000,
        fallback_to_llm_only=True,
        retrieval_triggers=None,
        project_context=None,
        chat_context=None,
    )
    sources = [
        SimpleNamespace(
            name="method1",
            enabled=True,
            ask_mode=False,
            priority=1,
            requires_synthesis=False,
            event_source=None,
            applicable_phases=None,
            enterprise_memory={
                "base_url": "https://em.example",
                "tenant_id": "emtenant1",
                "classification_context": "method1",
            },
            auth_config=None,
            request_config=None,
            response_config=None,
        ),
    ]
    _patch_session(monkeypatch, settings, sources)

    config = cbs._load_config_from_db("ihtenant1")
    assert config.context_sources[0].is_declarative is False


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
