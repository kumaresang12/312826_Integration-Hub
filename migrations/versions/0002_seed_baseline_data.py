"""seed baseline tenant and agent data

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-04
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _expand_env_placeholders(text: str) -> str:
    """Resolve ${VAR_NAME} placeholders in seed-data files from environment variables.

    Raises RuntimeError for any placeholder that is not set, so a misconfigured
    environment fails loudly rather than inserting a literal '${VAR}' into the DB.
    Only the curly-brace form ``${VAR}`` is matched — bare ``$word`` patterns are
    left untouched, which avoids clobbering any literal dollar signs in the data.
    """
    def _resolve(match: re.Match) -> str:
        var = match.group(1)
        value = os.environ.get(var)
        if value is None:
            raise RuntimeError(
                f"Seed data references env var ${{{var}}} but it is not set. "
                f"Ensure this variable is available when running Alembic migrations."
            )
        return value

    return re.sub(r"\$\{([^}]+)\}", _resolve, text)


def _load_json_array(path: Path) -> list[dict[str, Any]]:
    """Load a JSON array from *path*, resolving ${VAR} placeholders from env.

    Used by upgrade() where secrets must be fully resolved before DB insertion.
    Raises RuntimeError if any placeholder env var is not set.
    """
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        raw = handle.read()
    payload = json.loads(_expand_env_placeholders(raw))
    if not isinstance(payload, list):
        raise ValueError(f"Expected JSON array in {path}")
    return payload


def _load_json_array_raw(path: Path) -> list[dict[str, Any]]:
    """Load a JSON array from *path* WITHOUT resolving ${VAR} placeholders.

    Used by downgrade() which only needs static identifier fields (tenant_id,
    agent_id) for row deletion — secret values are never read.  This avoids
    requiring secret env vars to be set just to perform a downgrade.
    """
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise ValueError(f"Expected JSON array in {path}")
    return payload


def _parse_iso_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return None


def upgrade() -> None:
    bind = op.get_bind()

    app_env = os.environ.get("APP_ENV")
    if not app_env:
        raise RuntimeError(
            "APP_ENV environment variable is required to run seed migration "
            "(valid values: dev01, demo01, demo02, uat01, perf01)"
        )

    seed_dir = Path(__file__).resolve().parents[2] / "migrations" / "seed_data" / app_env
    if not seed_dir.is_dir():
        raise RuntimeError(
            f"No seed data directory found for APP_ENV={app_env!r}. "
            f"Expected: {seed_dir}"
        )

    tenants_path = seed_dir / "tenant_configs.json"
    agents_path = seed_dir / "agents.json"

    tenants = _load_json_array(tenants_path)
    agents = _load_json_array(agents_path)

    tenant_stmt = sa.text(
        """
        INSERT INTO ih_tenant_configs (
            tenant_id,
            tenant_name,
            litellm_proxy_url,
            litellm_api_key,
            llm_cache_config,
            mcp_server_urls,
            mcp_allowed_tools,
            enable_fallback_agent,
            fallback_agent_id,
            enable_secondary_agents,
            max_secondary_agents,
            agentic_mode_enabled,
            max_agentic_iterations,
            tools_requiring_approval,
            allowed_models
        ) VALUES (
            :tenant_id,
            :tenant_name,
            :litellm_proxy_url,
            :litellm_api_key,
            CAST(:llm_cache_config AS jsonb),
            :mcp_server_urls,
            :mcp_allowed_tools,
            :enable_fallback_agent,
            :fallback_agent_id,
            :enable_secondary_agents,
            :max_secondary_agents,
            :agentic_mode_enabled,
            :max_agentic_iterations,
            :tools_requiring_approval,
            :allowed_models
        )
        ON CONFLICT (tenant_id) DO UPDATE SET
            tenant_name = EXCLUDED.tenant_name,
            litellm_proxy_url = EXCLUDED.litellm_proxy_url,
            litellm_api_key = EXCLUDED.litellm_api_key,
            llm_cache_config = EXCLUDED.llm_cache_config,
            mcp_server_urls = EXCLUDED.mcp_server_urls,
            mcp_allowed_tools = EXCLUDED.mcp_allowed_tools,
            enable_fallback_agent = EXCLUDED.enable_fallback_agent,
            fallback_agent_id = EXCLUDED.fallback_agent_id,
            enable_secondary_agents = EXCLUDED.enable_secondary_agents,
            max_secondary_agents = EXCLUDED.max_secondary_agents,
            agentic_mode_enabled = EXCLUDED.agentic_mode_enabled,
            max_agentic_iterations = EXCLUDED.max_agentic_iterations,
            tools_requiring_approval = EXCLUDED.tools_requiring_approval,
            allowed_models = EXCLUDED.allowed_models
        """
    )

    for tenant in tenants:
        bind.execute(
            tenant_stmt,
            {
                "tenant_id": tenant["tenant_id"],
                "tenant_name": tenant["tenant_name"],
                "litellm_proxy_url": tenant["litellm_proxy_url"],
                "litellm_api_key": tenant.get("litellm_api_key"),
                "llm_cache_config": json.dumps(tenant.get("llm_cache_config")),
                "mcp_server_urls": json.dumps(tenant.get("mcp_server_urls", [])),
                "mcp_allowed_tools": json.dumps(tenant.get("mcp_allowed_tools")),
                "enable_fallback_agent": tenant.get("enable_fallback_agent", True),
                "fallback_agent_id": tenant.get("fallback_agent_id"),
                "enable_secondary_agents": tenant.get("enable_secondary_agents", True),
                "max_secondary_agents": tenant.get("max_secondary_agents", 3),
                "agentic_mode_enabled": tenant.get("agentic_mode_enabled", True),
                "max_agentic_iterations": tenant.get("max_agentic_iterations", 10),
                "tools_requiring_approval": json.dumps(
                    tenant.get("tools_requiring_approval")
                ),
                "allowed_models": json.dumps(tenant.get("allowed_models")),
            },
        )

    agent_stmt = sa.text(
        """
        INSERT INTO agent_registry (
            agent_id,
            tenant_id,
            agent_name,
            display_name,
            agent_type,
            provider,
            url,
            protocol_version,
            agent_card,
            runtime,
            skills,
            supported_input_modes,
            supported_output_modes,
            description,
            version,
            tags,
            dependencies,
            agent_metadata,
            marketplace_info,
            status,
            is_active,
            enabled,
            registered_at,
            last_executed_at
        ) VALUES (
            :agent_id,
            :tenant_id,
            :agent_name,
            :display_name,
            :agent_type,
            :provider,
            :url,
            :protocol_version,
            CAST(:agent_card AS jsonb),
            CAST(:runtime AS jsonb),
            CAST(:skills AS jsonb),
            :supported_input_modes,
            :supported_output_modes,
            :description,
            :version,
            :tags,
            :dependencies,
            CAST(:agent_metadata AS jsonb),
            CAST(:marketplace_info AS jsonb),
            :status,
            :is_active,
            :enabled,
            :registered_at,
            :last_executed_at
        )
        ON CONFLICT (agent_id) DO UPDATE SET
            tenant_id = EXCLUDED.tenant_id,
            agent_name = EXCLUDED.agent_name,
            display_name = EXCLUDED.display_name,
            agent_type = EXCLUDED.agent_type,
            provider = EXCLUDED.provider,
            url = EXCLUDED.url,
            protocol_version = EXCLUDED.protocol_version,
            agent_card = EXCLUDED.agent_card,
            runtime = EXCLUDED.runtime,
            skills = EXCLUDED.skills,
            supported_input_modes = EXCLUDED.supported_input_modes,
            supported_output_modes = EXCLUDED.supported_output_modes,
            description = EXCLUDED.description,
            version = EXCLUDED.version,
            tags = EXCLUDED.tags,
            dependencies = EXCLUDED.dependencies,
            agent_metadata = EXCLUDED.agent_metadata,
            marketplace_info = EXCLUDED.marketplace_info,
            status = EXCLUDED.status,
            is_active = EXCLUDED.is_active,
            enabled = EXCLUDED.enabled,
            registered_at = EXCLUDED.registered_at,
            last_executed_at = EXCLUDED.last_executed_at
        """
    )

    for agent in agents:
        bind.execute(
            agent_stmt,
            {
                "agent_id": agent["agent_id"],
                "tenant_id": agent.get("tenant_id", "default"),
                "agent_name": agent["agent_name"],
                "display_name": agent.get("display_name"),
                "agent_type": agent["agent_type"],
                "provider": agent["provider"],
                "url": agent.get("url"),
                "protocol_version": agent.get("protocol_version"),
                "agent_card": json.dumps(agent.get("agent_card")),
                "runtime": json.dumps(agent.get("runtime")),
                "skills": json.dumps(agent.get("skills")),
                "supported_input_modes": agent.get("supported_input_modes"),
                "supported_output_modes": agent.get("supported_output_modes"),
                "description": agent.get("description"),
                "version": agent.get("version", "1.0.0"),
                "tags": agent.get("tags"),
                "dependencies": agent.get("dependencies", []),
                "agent_metadata": json.dumps(agent.get("metadata", {})),
                "marketplace_info": json.dumps(agent.get("marketplace_info", {})),
                "status": agent.get("status", "active"),
                "is_active": agent.get("is_active", True),
                "enabled": agent.get("enabled", True),
                "registered_at": _parse_iso_datetime(agent.get("registered_at")),
                "last_executed_at": _parse_iso_datetime(agent.get("last_executed_at")),
            },
        )


def downgrade() -> None:
    bind = op.get_bind()

    app_env = os.environ.get("APP_ENV")
    if not app_env:
        raise RuntimeError(
            "APP_ENV environment variable is required to run seed migration "
            "(valid values: dev01, demo01, demo02, uat01, perf01)"
        )

    seed_dir = Path(__file__).resolve().parents[2] / "migrations" / "seed_data" / app_env
    if not seed_dir.is_dir():
        raise RuntimeError(
            f"No seed data directory found for APP_ENV={app_env!r}. "
            f"Expected: {seed_dir}"
        )

    tenants_path = seed_dir / "tenant_configs.json"
    agents_path = seed_dir / "agents.json"

    tenants = _load_json_array_raw(tenants_path)
    agents = _load_json_array_raw(agents_path)

    tenant_ids = [tenant.get("tenant_id") for tenant in tenants if tenant.get("tenant_id")]
    agent_ids = [agent.get("agent_id") for agent in agents if agent.get("agent_id")]

    if agent_ids:
        bind.execute(
            sa.text("DELETE FROM agent_registry WHERE agent_id = ANY(:agent_ids)"),
            {"agent_ids": agent_ids},
        )

    if tenant_ids:
        bind.execute(
            sa.text("DELETE FROM ih_tenant_configs WHERE tenant_id = ANY(:tenant_ids)"),
            {"tenant_ids": tenant_ids},
        )
