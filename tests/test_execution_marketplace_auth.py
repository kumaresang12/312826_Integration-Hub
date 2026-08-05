"""Unit tests for the execution-service marketplace auth helper.

These tests load ``src/execution_service/executor/marketplace_auth.py`` directly
(by file path) so they exercise the self-contained module without triggering the
execution-service package import side effects.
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
    / "marketplace_auth.py"
)

_spec = importlib.util.spec_from_file_location(
    "execution_marketplace_auth", _MODULE_PATH
)
ma = importlib.util.module_from_spec(_spec)
sys.modules["execution_marketplace_auth"] = ma
_spec.loader.exec_module(ma)  # type: ignore[union-attr]


_VALID_UUID = "b548f7d7-67d7-43db-9cc2-4e8aaaae72c4"


@pytest.fixture(autouse=True)
def _reset_state(monkeypatch):
    """Clear the module token cache and configure the API URL before each test."""
    ma._token_cache.clear()
    monkeypatch.setattr(ma, "MARKETPLACE_API_URL", "https://marketplace.test/graphql")
    yield
    ma._token_cache.clear()


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("oauth", "oauth"),
        ("OAuth2", "oauth2"),
        ("BearerToken", "jwt"),
        ("jwt", "jwt"),
        ("apiKey", "api_key"),
        ("api_key", "api_key"),
        ("none", "none"),
        ("", "none"),
        (None, "none"),
    ],
)
def test_map_auth_type(raw, expected):
    assert ma.map_auth_type(raw) == expected


def test_has_inline_auth_credentials_detects_oauth_client():
    auth = {
        "type": "oauth",
        "client_id": "cid",
        "client_secret": "secret",
        "token_endpoint": "https://idp/token",
    }
    assert ma.has_inline_auth_credentials(auth) is True


def test_has_inline_auth_credentials_detects_static_token():
    assert ma.has_inline_auth_credentials({"type": "jwt", "token": "abc"}) is True


def test_has_inline_auth_credentials_false_for_type_only():
    assert ma.has_inline_auth_credentials({"type": "oauth"}) is False


def test_has_inline_auth_credentials_detects_azure_ad():
    auth = {
        "type": "azure_ad",
        "tenant_id": "tenant-1",
        "client_id": "client-1",
        "client_secret": "secret-1",
    }
    assert ma.has_inline_auth_credentials(auth) is True
    assert ma.has_inline_auth_credentials({"type": "azure_ad", "tenant_id": "t"}) is False


def test_has_inline_auth_credentials_detects_gcp_service_account():
    assert ma.has_inline_auth_credentials(
        {"type": "gcp_service_account", "service_account_info": {"client_email": "sa@x"}}
    ) is True
    assert ma.has_inline_auth_credentials(
        {"type": "vertex_ai", "service_account_json": "{}"}
    ) is True
    assert ma.has_inline_auth_credentials({"type": "gcp_service_account"}) is False


def test_has_inline_auth_credentials_detects_sigv4():
    auth = {
        "type": "sigv4",
        "region": "eu-central-1",
        "access_key_id": "AKID",
        "secret_access_key": "SECRET",
    }
    assert ma.has_inline_auth_credentials(auth) is True
    # aws_ prefixed aliases are also accepted
    assert ma.has_inline_auth_credentials(
        {
            "type": "aws_sigv4",
            "aws_region": "us-east-1",
            "aws_access_key_id": "AKID",
            "aws_secret_access_key": "SECRET",
        }
    ) is True
    assert ma.has_inline_auth_credentials({"type": "sigv4", "region": "us-east-1"}) is False


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("azure", "azure_ad"),
        ("azure_ai_foundry", "azure_ad"),
        ("entra_id", "azure_ad"),
        ("gcp", "gcp_service_account"),
        ("vertex_ai", "gcp_service_account"),
        ("aws_sigv4", "sigv4"),
        ("iam", "sigv4"),
    ],
)
def test_map_auth_type_cloud_runtimes(raw, expected):
    assert ma.map_auth_type(raw) == expected


def test_get_contribution_id_from_metadata():
    assert ma.get_contribution_id_from_metadata(
        {"contribution_id": _VALID_UUID}
    ) == _VALID_UUID


def test_returns_empty_when_auth_type_none():
    runtime = {"http_config": {"auth": {"type": "none"}}}
    headers = asyncio.run(
        ma.resolve_agent_auth_headers(runtime, {"contribution_id": _VALID_UUID}, "tok")
    )
    assert headers == {}


def test_inline_token_skips_marketplace_fetch(monkeypatch):
    async def _boom(*args, **kwargs):
        raise AssertionError("marketplace fetch should not be called")

    monkeypatch.setattr(ma, "fetch_secret_details", _boom)

    runtime = {"http_config": {"auth": {"type": "jwt", "token": "inline-token"}}}
    headers = asyncio.run(
        ma.resolve_agent_auth_headers(runtime, {"contribution_id": _VALID_UUID}, "")
    )
    assert headers == {"Authorization": "Bearer inline-token"}


def test_oauth_fetches_marketplace_secret_when_no_inline_credentials(monkeypatch):
    async def _fake_secret(contribution_id, subject_token):
        assert contribution_id == _VALID_UUID
        return {
            "token_endpoint": "https://idp.test/token",
            "client_id": "cid",
            "client_secret": "csecret",
        }

    async def _fake_oauth(secret):
        return "oauth-access-token"

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)
    monkeypatch.setattr(ma, "fetch_oauth_token_inline", _fake_oauth)

    runtime = {"http_config": {"auth": {"type": "oauth"}}}
    metadata = {"contribution_id": _VALID_UUID}
    headers = asyncio.run(
        ma.resolve_agent_auth_headers(runtime, metadata, "subject-token")
    )
    assert headers == {"Authorization": "Bearer oauth-access-token"}


def test_legacy_agent_without_contribution_id_does_not_fetch_marketplace(monkeypatch):
    calls = {"count": 0}

    async def _fake_secret(*args, **kwargs):
        calls["count"] += 1
        return {"token": "x"}

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)

    runtime = {"http_config": {"auth": {"type": "oauth"}}}
    headers = asyncio.run(ma.resolve_agent_auth_headers(runtime, {}, "subject-token"))
    assert headers == {}
    assert calls["count"] == 0


def test_raises_when_marketplace_fetch_needed_but_no_caller_token():
    runtime = {"http_config": {"auth": {"type": "oauth"}}}
    metadata = {"contribution_id": _VALID_UUID}
    with pytest.raises(ValueError, match="Caller token is required"):
        asyncio.run(ma.resolve_agent_auth_headers(runtime, metadata, ""))


def test_fetch_secret_details_timeout_raises_value_error(monkeypatch):
    async def _fake_access_token(subject_token):
        return "mp-token"

    monkeypatch.setattr(ma, "get_marketplace_access_token", _fake_access_token)
    monkeypatch.setattr(ma, "MARKETPLACE_API_TIMEOUT", 15.0)

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            import httpx

            raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(ma.httpx, "AsyncClient", FakeClient)

    with pytest.raises(ValueError, match="fetchSecretDetails timed out"):
        asyncio.run(ma.fetch_secret_details(_VALID_UUID, "subject-token"))


def test_api_key_marketplace_fetch_returns_raw_header(monkeypatch):
    async def _fake_secret(contribution_id, subject_token):
        return {"token": "raw-api-key"}

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)

    runtime = {"http_config": {"auth": {"type": "api_key"}}}
    metadata = {"contribution_id": _VALID_UUID}
    headers = asyncio.run(
        ma.resolve_agent_auth_headers(runtime, metadata, "subject-token")
    )
    assert headers == {"Authorization": "raw-api-key"}


def test_token_is_cached_by_contribution_id(monkeypatch):
    calls = {"count": 0}

    async def _fake_secret(contribution_id, subject_token):
        calls["count"] += 1
        return {"token": "cached-token"}

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)

    runtime = {"http_config": {"auth": {"type": "jwt"}}}
    metadata = {"contribution_id": _VALID_UUID}

    async def _run_twice():
        first = await ma.resolve_agent_auth_headers(
            runtime, metadata, "subject-token"
        )
        second = await ma.resolve_agent_auth_headers(
            runtime, metadata, "subject-token"
        )
        return first, second

    first, second = asyncio.run(_run_twice())
    assert first == second == {"Authorization": "Bearer cached-token"}
    assert calls["count"] == 1
