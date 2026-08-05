"""Unit tests for the agent auth provider (multi-runtime auth support).

These tests load ``src/execution_service/executor/agent_auth_provider.py``
directly (by file path) so they exercise the self-contained module without
triggering execution-service package import side effects.

Coverage:
- ``normalize_auth_type`` alias mapping
- ``requires_request_signing`` gating
- ``resolve_auth_headers`` for azure_ad / gcp_service_account (mocked token fetch)
- ``resolve_auth_headers`` returns ``{}`` for signing types (sigv4)
- GCP service-account loading (dict / JSON string) and scope parsing
- ``sign_request`` SigV4 header production (skipped if botocore is unavailable)
"""

import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

_MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "execution_service"
    / "executor"
    / "agent_auth_provider.py"
)

_spec = importlib.util.spec_from_file_location("agent_auth_provider_under_test", _MODULE_PATH)
aap = importlib.util.module_from_spec(_spec)
sys.modules["agent_auth_provider_under_test"] = aap
_spec.loader.exec_module(aap)  # type: ignore[union-attr]


@pytest.fixture(autouse=True)
def _reset_singleton():
    """Reset the AgentAuthProvider singleton and its cache before each test."""
    aap.AgentAuthProvider._instance = None
    yield
    aap.AgentAuthProvider._instance = None


# ── normalize_auth_type ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("oauth", "jwt"),
        ("OAuth2", "jwt"),
        ("Bearer", "jwt"),
        ("bearer_token", "jwt"),
        ("apiKey", "api_key"),
        ("api_key", "api_key"),
        ("azure", "azure_ad"),
        ("Azure_AI_Foundry", "azure_ad"),
        ("entra", "azure_ad"),
        ("entra_id", "azure_ad"),
        ("azure_ad", "azure_ad"),
        ("gcp", "gcp_service_account"),
        ("vertex_ai", "gcp_service_account"),
        ("VertexAI", "gcp_service_account"),
        ("google_service_account", "gcp_service_account"),
        ("gcp_service_account", "gcp_service_account"),
        ("aws_sigv4", "sigv4"),
        ("aws_iam", "sigv4"),
        ("iam", "sigv4"),
        ("sigv4", "sigv4"),
        ("none", "none"),
        ("", "none"),
        (None, "none"),
    ],
)
def test_normalize_auth_type(raw, expected):
    assert aap.normalize_auth_type(raw) == expected


# ── requires_request_signing ───────────────────────────────────────────────────


@pytest.mark.parametrize(
    "auth_config,expected",
    [
        (None, False),
        ({}, False),
        ({"type": "sigv4"}, True),
        ({"type": "aws_sigv4"}, True),
        ({"type": "aws_iam"}, True),
        ({"type": "iam"}, True),
        ({"type": "jwt"}, False),
        ({"type": "azure_ad"}, False),
        ({"type": "gcp_service_account"}, False),
        ({"type": "api_key"}, False),
    ],
)
def test_requires_request_signing(auth_config, expected):
    assert aap.requires_request_signing(auth_config) is expected


# ── resolve_auth_headers: signing types produce no static header ───────────────


def test_resolve_auth_headers_signing_type_returns_empty():
    provider = aap.get_auth_provider()
    headers = asyncio.run(provider.resolve_auth_headers({"type": "sigv4", "region": "us-east-1"}))
    assert headers == {}


def test_resolve_auth_headers_none_returns_empty():
    provider = aap.get_auth_provider()
    assert asyncio.run(provider.resolve_auth_headers(None)) == {}
    assert asyncio.run(provider.resolve_auth_headers({"type": "none"})) == {}


# ── resolve_auth_headers: azure_ad ─────────────────────────────────────────────


def test_resolve_azure_ad_bearer_header(monkeypatch):
    provider = aap.get_auth_provider()

    captured = {}

    async def _fake_fetch(token_endpoint, client_id, client_secret, scope):
        captured["endpoint"] = token_endpoint
        captured["scope"] = scope
        return "azure-token-abc"

    monkeypatch.setattr(provider, "_fetch_oauth2_token", _fake_fetch)

    headers = asyncio.run(
        provider.resolve_auth_headers(
            {
                "type": "azure_ad",
                "tenant_id": "tenant-1",
                "client_id": "client-1",
                "client_secret": "secret-1",
            }
        )
    )

    assert headers == {"Authorization": "Bearer azure-token-abc"}
    assert "tenant-1" in captured["endpoint"]
    assert captured["scope"] == aap.DEFAULT_AZURE_SCOPE


def test_resolve_azure_ad_missing_fields_returns_empty(monkeypatch):
    provider = aap.get_auth_provider()
    headers = asyncio.run(
        provider.resolve_auth_headers({"type": "azure_ad", "tenant_id": "tenant-1"})
    )
    assert headers == {}


# ── resolve_auth_headers: gcp_service_account ──────────────────────────────────


_FAKE_SA_INFO = {
    "type": "service_account",
    "project_id": "proj-1",
    "client_email": "sa@proj-1.iam.gserviceaccount.com",
    "private_key": "-----BEGIN PRIVATE KEY-----\nfake\n-----END PRIVATE KEY-----\n",
    "token_uri": "https://oauth2.googleapis.com/token",
}


def test_resolve_gcp_bearer_header(monkeypatch):
    provider = aap.get_auth_provider()

    captured = {}

    async def _fake_fetch(info, scopes):
        captured["info"] = info
        captured["scopes"] = scopes
        return "gcp-token-xyz"

    monkeypatch.setattr(provider, "_fetch_gcp_token", _fake_fetch)

    headers = asyncio.run(
        provider.resolve_auth_headers(
            {"type": "gcp_service_account", "service_account_info": _FAKE_SA_INFO}
        )
    )

    assert headers == {"Authorization": "Bearer gcp-token-xyz"}
    assert captured["info"]["project_id"] == "proj-1"
    assert captured["scopes"] == list(aap.DEFAULT_GCP_SCOPES)


def test_resolve_gcp_missing_service_account_returns_empty():
    provider = aap.get_auth_provider()
    headers = asyncio.run(
        provider.resolve_auth_headers({"type": "gcp_service_account"})
    )
    assert headers == {}


# ── GCP helpers: service-account loading and scope parsing ─────────────────────


def test_load_gcp_service_account_info_from_dict():
    result = aap.AgentAuthProvider._load_gcp_service_account_info(
        {"service_account_info": _FAKE_SA_INFO}
    )
    assert result == _FAKE_SA_INFO


def test_load_gcp_service_account_info_from_json_string():
    import json

    result = aap.AgentAuthProvider._load_gcp_service_account_info(
        {"service_account_json": json.dumps(_FAKE_SA_INFO)}
    )
    assert result == _FAKE_SA_INFO


def test_load_gcp_service_account_info_invalid_json():
    result = aap.AgentAuthProvider._load_gcp_service_account_info(
        {"service_account_json": "not-json{"}
    )
    assert result is None


@pytest.mark.parametrize(
    "auth_config,expected",
    [
        ({}, list(aap.DEFAULT_GCP_SCOPES)),
        ({"scope": "https://a https://b"}, ["https://a", "https://b"]),
        ({"scopes": ["https://x", "https://y"]}, ["https://x", "https://y"]),
        ({"scopes": "https://only"}, ["https://only"]),
    ],
)
def test_gcp_scopes(auth_config, expected):
    assert aap.AgentAuthProvider._gcp_scopes(auth_config) == expected


# ── sign_request: SigV4 header production ──────────────────────────────────────


def _botocore_available() -> bool:
    try:
        import botocore.auth  # noqa: F401

        return True
    except ImportError:
        return False


@pytest.mark.skipif(not _botocore_available(), reason="botocore not installed")
def test_sign_request_produces_sigv4_headers():
    provider = aap.get_auth_provider()
    body = b'{"input": "hello"}'
    headers = provider.sign_request(
        {
            "type": "sigv4",
            "region": "eu-central-1",
            "service": "bedrock-agentcore",
            "access_key_id": "AKIDEXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        },
        "POST",
        "https://bedrock-agentcore.eu-central-1.amazonaws.com/runtimes/foo/invocations",
        {"Content-Type": "application/json"},
        body,
    )

    assert "Authorization" in headers
    assert headers["Authorization"].startswith("AWS4-HMAC-SHA256")
    assert "eu-central-1" in headers["Authorization"]
    assert "bedrock-agentcore" in headers["Authorization"]
    # A signing timestamp header must be present.
    assert any(k.lower() == "x-amz-date" for k in headers)


@pytest.mark.skipif(not _botocore_available(), reason="botocore not installed")
def test_sign_request_includes_session_token():
    provider = aap.get_auth_provider()
    headers = provider.sign_request(
        {
            "type": "sigv4",
            "region": "us-east-1",
            "access_key_id": "AKIDEXAMPLE",
            "secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "session_token": "session-token-123",
        },
        "POST",
        "https://bedrock-agentcore.us-east-1.amazonaws.com/foo",
        {"Content-Type": "application/json"},
        b"{}",
    )
    assert any(k.lower() == "x-amz-security-token" for k in headers)


def test_sign_request_missing_fields_returns_empty():
    provider = aap.get_auth_provider()
    headers = provider.sign_request(
        {"type": "sigv4"},
        "POST",
        "https://example.com/foo",
        {"Content-Type": "application/json"},
        b"{}",
    )
    assert headers == {}
