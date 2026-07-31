import sys
from pathlib import Path

import requests

# Mirror import-path setup pattern used by existing tests.
_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
for p in (_src, _pkg):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from reinvention_ai_integration_hub.auth import keycloak


def test_check_decision_calls_decision_api_and_allows(monkeypatch):
    called = {}

    class _Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"decision": "allow"}

    def _fake_post(url, json, headers, timeout, verify):
        called["url"] = url
        called["json"] = json
        called["headers"] = headers
        called["timeout"] = timeout
        called["verify"] = verify
        return _Response()

    monkeypatch.setattr(keycloak, "DECISION_API_URL", "http://localhost:8003")
    monkeypatch.setattr(keycloak.requests, "post", _fake_post)

    allowed = keycloak.check_decision(
        token_claims={"sub": "user-1"},
        resource="integration-hub",
        action="access",
        token_str="sample-token",
        endpoint="/v1/chat/completions",
        method="POST",
        mode="ask",
        trace_id="trace-1",
        request_id="req-1",
    )

    assert allowed is True
    assert called["url"] == "http://localhost:8003/v1/policies/decide"
    assert called["json"]["data"]["api"] == {
        "uri": "/v1/chat/completions",
        "verb": "POST",
    }
    assert called["json"]["data"]["agentMode"] == "ask"
    assert called["headers"]["Authorization"] == "Bearer sample-token"
    assert called["headers"]["x-trace-id"] == "trace-1"
    assert called["headers"]["x-request-id"] == "req-1"


def test_check_decision_denies_when_decision_api_fails(monkeypatch):
    def _failing_post(*args, **kwargs):
        raise requests.RequestException("Decision API unreachable")

    monkeypatch.setattr(keycloak, "DECISION_API_URL", "http://localhost:8003")
    monkeypatch.setattr(keycloak.requests, "post", _failing_post)

    allowed = keycloak.check_decision(
        token_claims={"sub": "user-1"},
        resource="integration-hub",
        action="access",
        token_str="sample-token",
        endpoint="/v1/chat/completions",
        method="POST",
    )

    assert allowed is False


def test_check_decision_bypasses_when_flag_disabled(monkeypatch):
    monkeypatch.setattr(keycloak, "DECISION_API_ENABLED", False)
    monkeypatch.setattr(keycloak, "DECISION_API_URL", "")

    allowed = keycloak.check_decision(
        token_claims={"sub": "user-1"},
        resource="integration-hub",
        action="access",
        token_str="sample-token",
        endpoint="/v1/chat/completions/stream",
        method="POST",
    )

    assert allowed is True


def test_check_decision_denies_when_flag_enabled_but_url_missing(monkeypatch):
    monkeypatch.setattr(keycloak, "DECISION_API_ENABLED", True)
    monkeypatch.setattr(keycloak, "DECISION_API_URL", "")

    allowed = keycloak.check_decision(
        token_claims={"sub": "user-1"},
        resource="integration-hub",
        action="access",
        token_str="sample-token",
        endpoint="/v1/chat/completions/stream",
        method="POST",
    )

    assert allowed is False