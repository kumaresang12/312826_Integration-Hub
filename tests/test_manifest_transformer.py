"""Unit tests for the new marketplace manifest transformer template."""

import asyncio
import sys
from pathlib import Path

import pytest

# The transformer uses "from services...", "from auth...", "from models..."
# imports, which require src/reinvention_ai_integration_hub on sys.path.
_INNER_SRC = Path(__file__).resolve().parents[1] / "src" / "reinvention_ai_integration_hub"
if str(_INNER_SRC) not in sys.path:
    sys.path.insert(0, str(_INNER_SRC))

from services import manifest_transformer as mt  # noqa: E402


def _base_manifest() -> dict:
    return {
        "assetType": "Agent",
        "contributionId": "b548f7d7-67d7-43db-9cc2-4e8aaaae72c4",
        "contributionType": "Deployed",
        "assetName": "Author Agent",
        "description": "Generates email drafts",
        "version": "2.1.0",
        "publisher": "SynOps I2P Team",
        "active": True,
        "capabilities": ["I2P", "Email"],
        "integration": ["ServiceNow"],
        "a2acompliant": True,
        "agentasMCP": False,
        "authType": "oauth",
        "hasUI": False,
        "usecases": [
            {"title": "Email Generation", "description": "Generate email drafts"}
        ],
        "input_output": {
            "input": {
                "sample_request": {"request_body": {"message": "message/send foo"}},
                "input_parameters": {
                    "required": [
                        {"name": "workflow_id", "type": "String", "description": "wf"}
                    ]
                },
            },
            "output": {
                "output_schema": {
                    "properties": {
                        "response": {"type": "string", "description": "result"}
                    }
                }
            },
        },
        "agentdetails": {
            "url": "https://agent.example.com/i2p-a2a/api/a2a/author",
            "method": "POST",
        },
        "agentcarddetails": {
            "agentAsA2A": {
                "enabled": True,
                "server": {
                    "agent_card_path_url": "https://agent.example.com/i2p-a2a/.well-known/agent-card.json",
                    "authentication": {
                        "enabled": True,
                        "type": "",
                        "headers": {"X-Custom": "v1"},
                    },
                },
            }
        },
    }


# ── Validation ────────────────────────────────────────────────────────────────


def test_validation_requires_asset_name_and_contribution_id():
    with pytest.raises(ValueError) as exc:
        mt._validate_marketplace_manifest({"assetType": "Agent"})
    msg = str(exc.value)
    assert "assetName" in msg
    assert "contributionId" in msg
    assert "agentdetails.url" in msg


def test_validation_rejects_non_uuid_contribution_id():
    manifest = _base_manifest()
    manifest["contributionId"] = "not-a-uuid"
    with pytest.raises(ValueError) as exc:
        mt._validate_marketplace_manifest(manifest)
    assert "valid UUID" in str(exc.value)


def test_validation_passes_for_valid_manifest():
    mt._validate_marketplace_manifest(_base_manifest())


# ── Runtime / helpers ─────────────────────────────────────────────────────────


def test_detect_a2a_method_new_template():
    assert mt._detect_a2a_method(_base_manifest()) == "message/send"


def test_map_auth_type():
    assert mt._map_auth_type("oauth") == "jwt"
    assert mt._map_auth_type("bearertoken") == "jwt"
    assert mt._map_auth_type("apikey") == "api_key"
    assert mt._map_auth_type("") == "none"


def test_build_runtime_uses_agentdetails():
    runtime = mt._build_runtime(_base_manifest())
    http = runtime["http_config"]
    assert http["base_url"] == "https://agent.example.com/i2p-a2a/api/a2a"
    assert http["endpoints"]["execute"]["path"] == "/author"
    assert http["http_method"] == "POST"
    assert http["auth"] == {"type": "jwt"}
    assert http["headers"]["X-Custom"] == "v1"
    assert runtime["a2a_method"] == "message/send"


def test_agent_card_key_resolves_agent_as_a2a():
    manifest = _base_manifest()
    block = mt._get_agent_as_a2a(manifest)
    assert block.get("enabled") is True
    runtime = mt._build_runtime(manifest)
    assert (
        runtime["http_config"]["endpoints"]["agent_card"]["path"]
        == "/i2p-a2a/.well-known/agent-card.json"
    )


def test_build_tags_from_capabilities_and_integration():
    tags = mt._build_tags(_base_manifest())
    assert "I2P" in tags
    assert "ServiceNow" in tags


def test_build_marketplace_info():
    info = mt._build_marketplace_info(_base_manifest())
    assert info["contribution_id"] == "b548f7d7-67d7-43db-9cc2-4e8aaaae72c4"
    assert info["contribution_type"] == "Deployed"
    assert info["a2a_compliant"] is True
    assert info["agent_as_mcp"] is False
    assert info["has_ui"] is False
    assert info["active"] is True


# ── Auth token resolution ─────────────────────────────────────────────────────


def test_resolve_agent_auth_token_oauth(monkeypatch):
    async def fake_secret(cid, token):
        return {
            "client_id": "abc",
            "client_secret": "xyz",
            "token_endpoint": "https://idp.example.com/token",
            "client_scope": "openid",
        }

    async def fake_oauth(secret):
        assert secret["client_id"] == "abc"
        return "oauth-token-123"

    monkeypatch.setattr(mt, "_fetch_secret_details", fake_secret)
    monkeypatch.setattr(mt, "_fetch_oauth_token_inline", fake_oauth)

    token = asyncio.run(
        mt._resolve_agent_auth_token(_base_manifest(), "cid", "subj")
    )
    assert token == "oauth-token-123"


def test_resolve_agent_auth_token_direct(monkeypatch):
    manifest = _base_manifest()
    manifest["authType"] = "jwt"

    async def fake_secret(cid, token):
        return {"token": "direct-token-456"}

    monkeypatch.setattr(mt, "_fetch_secret_details", fake_secret)

    token = asyncio.run(mt._resolve_agent_auth_token(manifest, "cid", "subj"))
    assert token == "direct-token-456"


# ── Full transform ────────────────────────────────────────────────────────────


def test_transform_maps_new_template(monkeypatch):
    manifest = _base_manifest()

    monkeypatch.setattr(mt, "_validate_and_normalize_base_url", lambda u: u.rstrip("/"))

    async def fake_card(m, cid, subj):
        return {}  # no card skills -> usecases fallback

    monkeypatch.setattr(mt, "_fetch_agent_card", fake_card)

    result = asyncio.run(
        mt.transform_marketplace_manifest(manifest, "tenant-1", "subject-token")
    )

    assert result.agent_id == "b548f7d7-67d7-43db-9cc2-4e8aaaae72c4"
    assert result.agent_name == "Author Agent"
    assert result.display_name == "Author Agent"
    assert result.version == "2.1.0"
    assert result.enabled is True
    assert result.is_active is True
    # Skills fall back to usecases when the card has none.
    assert result.skills[0]["name"] == "Email Generation"
    assert result.metadata["contribution_id"] == manifest["contributionId"]


def test_transform_inactive_agent(monkeypatch):
    manifest = _base_manifest()
    manifest["active"] = False

    monkeypatch.setattr(mt, "_validate_and_normalize_base_url", lambda u: u.rstrip("/"))

    async def fake_card(m, cid, subj):
        return {}

    monkeypatch.setattr(mt, "_fetch_agent_card", fake_card)

    result = asyncio.run(
        mt.transform_marketplace_manifest(manifest, "tenant-1", "subject-token")
    )
    assert result.enabled is False
    assert result.is_active is False
    assert result.status == "inactive"


def test_transform_uses_llm_when_card_has_skills(monkeypatch):
    manifest = _base_manifest()

    monkeypatch.setattr(mt, "_validate_and_normalize_base_url", lambda u: u.rstrip("/"))

    async def fake_card(m, cid, subj):
        return {"name": "Author", "skills": [{"id": "s1", "name": "Card Skill"}]}

    captured = {}

    async def fake_llm(card_skills, usecases, tenant_id):
        captured["card_skills"] = card_skills
        captured["usecases"] = usecases
        return [{"id": "merged", "name": "Merged Skill"}]

    monkeypatch.setattr(mt, "_fetch_agent_card", fake_card)
    monkeypatch.setattr(mt, "_generate_skills_via_llm", fake_llm)

    result = asyncio.run(
        mt.transform_marketplace_manifest(manifest, "tenant-1", "subject-token")
    )

    assert result.skills == [{"id": "merged", "name": "Merged Skill"}]
    assert captured["card_skills"][0]["name"] == "Card Skill"
    assert captured["usecases"][0]["title"] == "Email Generation"


def test_transform_propagates_card_fetch_failure(monkeypatch):
    manifest = _base_manifest()

    monkeypatch.setattr(mt, "_validate_and_normalize_base_url", lambda u: u.rstrip("/"))

    async def boom(m, cid, subj):
        raise ValueError("secret fetch failed")

    monkeypatch.setattr(mt, "_fetch_agent_card", boom)

    with pytest.raises(ValueError) as exc:
        asyncio.run(
            mt.transform_marketplace_manifest(manifest, "tenant-1", "subject-token")
        )
    assert "secret fetch failed" in str(exc.value)
