"""Unit tests for the execution-service standalone marketplace auth helper.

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


# ── map_auth_type ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("oauth", "jwt"),
        ("OAuth2", "jwt"),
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


# ── resolve_marketplace_auth_headers: no-op cases ───────────────────────────────


def test_returns_empty_when_no_contribution_id():
    headers = asyncio.run(
        ma.resolve_marketplace_auth_headers({"auth_type": "jwt"}, "subject-token")
    )
    assert headers == {}


def test_returns_empty_when_auth_type_none():
    info = {"contribution_id": _VALID_UUID, "auth_type": "none"}
    headers = asyncio.run(ma.resolve_marketplace_auth_headers(info, "subject-token"))
    assert headers == {}


def test_raises_when_subject_token_missing():
    info = {"contribution_id": _VALID_UUID, "auth_type": "jwt"}
    with pytest.raises(ValueError):
        asyncio.run(ma.resolve_marketplace_auth_headers(info, ""))


# ── resolve_marketplace_auth_headers: jwt / api_key / oauth ─────────────────────


def test_jwt_returns_bearer_header(monkeypatch):
    async def _fake_secret(contribution_id, subject_token):
        assert contribution_id == _VALID_UUID
        assert subject_token == "subject-token"
        return {"token": "jwt-token-123"}

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)

    info = {"contribution_id": _VALID_UUID, "auth_type": "jwt"}
    headers = asyncio.run(ma.resolve_marketplace_auth_headers(info, "subject-token"))
    assert headers == {"Authorization": "Bearer jwt-token-123"}


def test_api_key_returns_raw_header(monkeypatch):
    async def _fake_secret(contribution_id, subject_token):
        return {"token": "raw-api-key"}

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)

    info = {"contribution_id": _VALID_UUID, "auth_type": "apiKey"}
    headers = asyncio.run(ma.resolve_marketplace_auth_headers(info, "subject-token"))
    assert headers == {"Authorization": "raw-api-key"}


def test_oauth_exchanges_for_bearer(monkeypatch):
    async def _fake_secret(contribution_id, subject_token):
        return {
            "token_endpoint": "https://idp.test/token",
            "client_id": "cid",
            "client_secret": "csecret",
        }

    async def _fake_oauth(secret):
        assert secret["client_id"] == "cid"
        return "oauth-access-token"

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)
    monkeypatch.setattr(ma, "fetch_oauth_token_inline", _fake_oauth)

    info = {"contribution_id": _VALID_UUID, "auth_type": "oauth"}
    headers = asyncio.run(ma.resolve_marketplace_auth_headers(info, "subject-token"))
    assert headers == {"Authorization": "Bearer oauth-access-token"}


# ── caching by contribution_id ──────────────────────────────────────────────────


def test_token_is_cached_by_contribution_id(monkeypatch):
    calls = {"count": 0}

    async def _fake_secret(contribution_id, subject_token):
        calls["count"] += 1
        return {"token": "cached-token"}

    monkeypatch.setattr(ma, "fetch_secret_details", _fake_secret)

    info = {"contribution_id": _VALID_UUID, "auth_type": "jwt"}

    async def _run_twice():
        first = await ma.resolve_marketplace_auth_headers(info, "subject-token")
        second = await ma.resolve_marketplace_auth_headers(info, "subject-token")
        return first, second

    first, second = asyncio.run(_run_twice())
    assert first == second == {"Authorization": "Bearer cached-token"}
    # Secret fetched only once; second call served from cache.
    assert calls["count"] == 1
