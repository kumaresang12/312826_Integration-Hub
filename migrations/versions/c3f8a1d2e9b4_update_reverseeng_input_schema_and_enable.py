"""update reverseeng-013 input schema and enable agent

Revision ID: c3f8a1d2e9b4
Revises: b7a4c2d9e8f1
Create Date: 2026-06-21 00:00:00.000000

Updates the runtime.input_schema for reverseeng-013 to the new source-object
structure that matches the /run endpoint contract, and sets enabled = true.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c3f8a1d2e9b4"
down_revision: Union[str, None] = "b7a4c2d9e8f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# New input_schema (hardcoded -- same across all envs)
# ---------------------------------------------------------------------------

_NEW_INPUT_SCHEMA: dict[str, Any] = {
    "source": {
        "type": "object",
        "required": True,
        "description": "Source repository details for cloning and analysis",
        "properties": {
            "url": {
                "type": "string",
                "required": True,
                "description": "Git repository URL (GitLab or GitHub) to clone and analyse",
            },
            "branch": {
                "type": "string",
                "required": True,
                "default": "main",
                "description": "Branch to checkout for analysis",
            },
            "token": {
                "type": "string",
                "required": True,
                "description": "Personal access token for authenticating with the Git provider",
            },
        },
    },
    "mode": {
        "type": "string",
        "required": True,
        "default": "full-analysis",
        "description": "Analysis mode to execute (e.g. full-analysis, reverse)",
    },
    "wait_for_completion": {
        "type": "boolean",
        "required": True,
        "default": True,
        "description": "Whether to wait for the full pipeline to complete before returning",
    },
    "wait_timeout_ms": {
        "type": "integer",
        "required": True,
        "default": 900000,
        "description": "Maximum time in milliseconds to wait for pipeline completion",
    },
    "pushOutputDocs": {
        "type": "boolean",
        "required": True,
        "default": True,
        "description": "Whether to push generated documentation back to the repository",
    },
}

_OLD_INPUT_SCHEMA: dict[str, Any] = {
    "repoUrl": {
        "type": "string",
        "required": True,
        "description": "Git repository URL (GitLab or GitHub) to clone and analyse",
    },
    "branch": {
        "type": "string",
        "required": True,
        "default": "main",
        "description": "Branch to checkout for analysis",
    },
    "token": {
        "type": "string",
        "required": True,
        "description": "Personal access token for authenticating with the Git provider",
    },
    "userIntent": {
        "type": "string",
        "required": True,
        "description": "The documentation generation intent or instruction from the user",
    },
    "options": {
        "type": "object",
        "required": True,
        "description": "Optional flags controlling documentation output sections",
        "properties": {
            "includeDiagrams": {
                "type": "boolean",
                "default": True,
                "description": "Whether to include architecture and flow diagrams",
            },
            "includeCriticReview": {
                "type": "boolean",
                "default": True,
                "description": "Whether to include the verification critic review",
            },
            "includeTechnicalAppendix": {
                "type": "boolean",
                "default": True,
                "description": "Whether to include the detailed technical appendix",
            },
        },
    },
    "waitForCompletion": {
        "type": "boolean",
        "required": True,
        "default": True,
        "description": "Whether to wait for the full pipeline to complete before returning",
    },
    "waitTimeoutMs": {
        "type": "integer",
        "required": True,
        "default": 900000,
        "description": "Maximum time in milliseconds to wait for pipeline completion",
    },
    "pushOutputDocs": {
        "type": "boolean",
        "required": True,
        "default": True,
        "description": "Whether to push generated documentation back to the repository",
    },
}

_AGENT_ID = "reverseeng-013"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_app_env() -> str:
    app_env = os.environ.get("APP_ENV")
    if not app_env:
        raise RuntimeError(
            "APP_ENV environment variable is required to run this migration "
            "(valid values: dev01, demo01, demo02, uat01, devops11)"
        )
    return app_env


def _load_seed_agents(app_env: str) -> list[dict[str, Any]]:
    seed_path = (
        Path(__file__).resolve().parents[2]
        / "migrations"
        / "seed_data"
        / app_env
        / "agents.json"
    )
    if not seed_path.exists():
        raise RuntimeError(
            f"Seed agents file not found for APP_ENV={app_env!r}. Expected: {seed_path}"
        )
    with seed_path.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    if not isinstance(payload, list):
        raise ValueError(f"Expected JSON array in {seed_path}")
    return payload


def _get_agent_runtime(agents: list[dict[str, Any]], agent_id: str) -> dict[str, Any]:
    for agent in agents:
        if agent.get("agent_id") == agent_id:
            return dict(agent.get("runtime") or {})
    raise ValueError(f"Agent {agent_id!r} not found in seed agents.json")


def _update_runtime(bind: Any, agent_id: str, runtime: dict) -> None:
    stmt = sa.text(
        "UPDATE agent_registry SET runtime = CAST(:runtime AS jsonb) WHERE agent_id = :agent_id"
    )
    bind.execute(stmt, {"agent_id": agent_id, "runtime": json.dumps(runtime)})


def _update_enabled(bind: Any, agent_id: str, enabled: bool) -> None:
    stmt = sa.text(
        "UPDATE agent_registry SET enabled = :enabled WHERE agent_id = :agent_id"
    )
    bind.execute(stmt, {"agent_id": agent_id, "enabled": enabled})


# ---------------------------------------------------------------------------
# Upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    """
    1. Read current runtime from seed data (carries the env-specific http_config).
    2. Replace input_schema with the new source-object structure.
    3. Write merged runtime back to agent_registry.
    4. Set enabled = true for reverseeng-013.
    """
    app_env = _require_app_env()
    bind = op.get_bind()
    agents = _load_seed_agents(app_env)

    runtime = _get_agent_runtime(agents, _AGENT_ID)
    runtime["input_schema"] = _NEW_INPUT_SCHEMA
    _update_runtime(bind, _AGENT_ID, runtime)
    _update_enabled(bind, _AGENT_ID, True)


# ---------------------------------------------------------------------------
# Downgrade
# ---------------------------------------------------------------------------

def downgrade() -> None:
    """
    Restore original input_schema and set enabled = false.
    """
    app_env = _require_app_env()
    bind = op.get_bind()
    agents = _load_seed_agents(app_env)

    runtime = _get_agent_runtime(agents, _AGENT_ID)
    runtime["input_schema"] = _OLD_INPUT_SCHEMA
    _update_runtime(bind, _AGENT_ID, runtime)
    _update_enabled(bind, _AGENT_ID, False)
