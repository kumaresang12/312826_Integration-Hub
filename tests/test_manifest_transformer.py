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


def test_detect_a2a_method_streaming():
    card = {
        "protocolVersion": "0.3.0",
        "capabilities": {"streaming": True},
    }
    assert mt._detect_a2a_method(_base_manifest(), card) == "message/stream"


def _compliance_agent_card() -> dict:
    return {
        "capabilities": {
            "extensions": [
                {
                    "params": {
                        "execution": {
                            "trigger_endpoint": "https://mysredev2.gvsmb.com/codecompliance",
                            "input_schema": {
                                "type": "object",
                                "properties": {
                                    "repo_url": {"type": "string"},
                                    "branch": {"type": "string"},
                                },
                                "required": ["repo_url", "branch"],
                            },
                            "output_schema": {
                                "type": "object",
                                "properties": {"text": {"type": "string"}},
                            },
                        }
                    }
                }
            ],
            "streaming": True,
        },
        "protocolVersion": "0.3.0",
        "skills": [
            {
                "id": "code_compliance_audit",
                "name": "Code Compliance Audit",
                "examples": ['{"repo_url": "https://gitlab.example.com/app.git"}'],
            }
        ],
        "url": "https://mysredev2.gvsmb.com/codecompliance/",
    }


def test_extract_schema_hints_from_extensions():
    hints = mt._extract_schema_hints_from_agent_card(_compliance_agent_card())
    assert hints["streaming"] is True
    assert hints["protocol_version"] == "0.3.0"
    assert len(hints["input_schemas"]) >= 1
    assert hints["input_schemas"][0]["schema"]["properties"]["repo_url"]["type"] == "string"
    assert "https://mysredev2.gvsmb.com/codecompliance" in hints["trigger_endpoints"]
    assert hints["skill_examples"]


def test_normalize_runtime_input_schema_from_json_schema():
    schema = {
        "type": "object",
        "properties": {
            "repo_url": {"type": "string", "description": "Git URL"},
            "branch": {"type": "string", "default": "main"},
        },
        "required": ["repo_url"],
    }
    normalized = mt._normalize_runtime_input_schema(schema)
    assert normalized["repo_url"]["required"] is True
    assert normalized["branch"]["required"] is False
    assert normalized["branch"]["default"] == "main"


def test_normalize_runtime_output_schema_sets_display_true():
    schema = {
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "Compliance result"},
            "status": {"type": "string", "description": "Run status"},
        },
    }
    normalized = mt._normalize_runtime_output_schema(schema)
    assert normalized["text"]["display"] is True
    assert normalized["status"]["display"] is True


def test_build_output_schema_sets_display_true():
    manifest = _base_manifest()
    schema = mt._build_output_schema(manifest)
    assert schema["response"]["display"] is True


def test_finalize_runtime_forces_streaming_method():
    manifest = _base_manifest()
    card = _compliance_agent_card()
    runtime = mt._finalize_runtime_config(
        {"input_schema": card["capabilities"]["extensions"][0]["params"]["execution"]["input_schema"]},
        manifest,
        card,
    )
    assert runtime["a2a_method"] == "message/stream"
    assert runtime["http_config"]["endpoints"]["execute"]["path"] == "/"
    assert runtime["http_config"]["base_url"] == manifest["agentdetails"]["url"].rstrip("/")
    assert "repo_url" in runtime["input_schema"]


def test_finalize_runtime_keeps_template_auth_not_agent_card():
    manifest = _base_manifest()
    manifest["authType"] = "oauth"
    card = _compliance_agent_card()
    card["securitySchemes"] = {"BearerAuth": {"type": "http", "scheme": "bearer"}}
    runtime = mt._finalize_runtime_config({}, manifest, card)
    assert runtime["http_config"]["auth"] == {"type": "oauth"}
    assert runtime["http_config"]["headers"]["X-Custom"] == "v1"


def test_resolve_manifest_url_falls_back_to_agent_card():
    manifest = {"agentdetails": {}}
    card = {"url": "https://agent.example.com/run"}
    assert mt._resolve_manifest_url(manifest, card) == "https://agent.example.com/run"


def test_map_auth_type():
    assert mt._map_auth_type("oauth") == "oauth"
    assert mt._map_auth_type("oauth2") == "oauth2"
    assert mt._map_auth_type("bearertoken") == "jwt"
    assert mt._map_auth_type("apikey") == "api_key"
    assert mt._map_auth_type("") == "none"


def test_build_runtime_uses_agentdetails():
    runtime = mt._build_runtime(_base_manifest())
    http = runtime["http_config"]
    assert http["base_url"] == "https://agent.example.com/i2p-a2a/api/a2a/author"
    assert http["endpoints"]["execute"]["path"] == "/"
    assert http["http_method"] == "POST"
    assert http["auth"] == {"type": "oauth"}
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


def test_build_marketplace_info_includes_execution_fields():
    manifest = _base_manifest()
    info = mt._build_marketplace_info(manifest)
    assert info["contribution_id"] == "b548f7d7-67d7-43db-9cc2-4e8aaaae72c4"
    assert info["contribution_type"] == "Deployed"
    assert info["a2a_compliant"] is True
    assert info["agent_as_mcp"] is False
    assert info["has_ui"] is False
    assert info["active"] is True
    assert info["auth_type"] == "oauth"


def test_transform_marketplace_info_is_reference_only(monkeypatch):
    manifest = _base_manifest()
    monkeypatch.setattr(mt, "_validate_and_normalize_base_url", lambda u: u.rstrip("/"))

    async def fake_card(m, cid, subj):
        return {}

    monkeypatch.setattr(mt, "_fetch_agent_card", fake_card)

    result = asyncio.run(
        mt.transform_marketplace_manifest(manifest, "tenant-1", "subject-token")
    )
    assert result.metadata["contribution_id"] == manifest["contributionId"]
    assert result.metadata["auth_type"] == "oauth"
    assert result.runtime["http_config"]["auth"]["type"] == "oauth"
    assert result.marketplace_info["authType"] == "oauth"
    assert "contribution_id" not in result.marketplace_info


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


def test_fetch_secret_details_timeout_raises_value_error(monkeypatch):
    monkeypatch.setattr(mt, "MARKETPLACE_API_URL", "https://marketplace.example.com/graphql")

    async def fake_access_token(subject_token):
        return "mp-token"

    monkeypatch.setattr(mt, "_get_marketplace_access_token", fake_access_token)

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

    monkeypatch.setattr(mt.httpx, "AsyncClient", FakeClient)

    with pytest.raises(ValueError, match="fetchSecretDetails timed out"):
        asyncio.run(
            mt._fetch_secret_details(
                "b548f7d7-67d7-43db-9cc2-4e8aaaae72c4", "subj"
            )
        )


def test_fetch_agent_card_falls_back_when_auth_resolution_fails(monkeypatch):
    manifest = _base_manifest()
    monkeypatch.setattr(mt, "_validate_and_normalize_base_url", lambda u: u.rstrip("/"))
    monkeypatch.setattr(mt, "_enforce_agent_card_url_allowlist", lambda u: None)

    async def fail_auth(m, cid, subj):
        raise ValueError("Marketplace fetchSecretDetails timed out")

    monkeypatch.setattr(mt, "_resolve_agent_auth_token", fail_auth)

    class FakeResponse:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {"name": "test-agent", "skills": []}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, headers=None):
            assert "Authorization" not in (headers or {})
            return FakeResponse()

    monkeypatch.setattr(mt.httpx, "AsyncClient", FakeClient)

    card = asyncio.run(
        mt._fetch_agent_card(manifest, manifest["contributionId"], "subj")
    )
    assert card["name"] == "test-agent"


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

    async def fake_llm(manifest_in, agent_card, base_url, tenant_id):
        captured["agent_card"] = agent_card
        captured["manifest"] = manifest_in
        captured["base_url"] = base_url
        runtime = mt._finalize_runtime_config(
            {
                "input_schema": {
                    "workflow_id": {"type": "string", "required": True}
                }
            },
            manifest_in,
            agent_card,
        )
        return {
            "skills": [{"id": "merged", "name": "Merged Skill"}],
            "runtime": runtime,
        }

    monkeypatch.setattr(mt, "_fetch_agent_card", fake_card)
    monkeypatch.setattr(mt, "_generate_agent_config_via_llm", fake_llm)

    result = asyncio.run(
        mt.transform_marketplace_manifest(manifest, "tenant-1", "subject-token")
    )

    assert result.skills == [{"id": "merged", "name": "Merged Skill"}]
    assert result.runtime["a2a_method"] == "message/send"
    assert result.runtime["http_config"]["endpoints"]["execute"]["path"] == "/"
    assert "workflow_id" in result.runtime["input_schema"]
    assert captured["agent_card"]["skills"][0]["name"] == "Card Skill"
    assert captured["manifest"]["assetName"] == "Author Agent"


def test_agent_card_allowlist_rejects_empty_config(monkeypatch):
    monkeypatch.delenv("AGENT_CARD_ALLOWED_HOSTS", raising=False)
    with pytest.raises(ValueError, match="AGENT_CARD_ALLOWED_HOSTS is empty"):
        mt._enforce_agent_card_url_allowlist("https://agent.example.com/card.json")


def test_agent_card_allowlist_rejects_unknown_host(monkeypatch):
    monkeypatch.setenv("AGENT_CARD_ALLOWED_HOSTS", "allowed.example.com")
    with pytest.raises(ValueError, match="not in AGENT_CARD_ALLOWED_HOSTS"):
        mt._enforce_agent_card_url_allowlist("https://other.example.com/card.json")


def test_agent_card_allowlist_allows_subdomain(monkeypatch):
    monkeypatch.setenv("AGENT_CARD_ALLOWED_HOSTS", "example.com")
    mt._enforce_agent_card_url_allowlist("https://agent.example.com/card.json")


def test_agent_card_allowlist_wildcard_allows_any_host(monkeypatch):
    monkeypatch.setenv("AGENT_CARD_ALLOWED_HOSTS", "*")
    mt._enforce_agent_card_url_allowlist("https://any-host.example.com/card.json")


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
