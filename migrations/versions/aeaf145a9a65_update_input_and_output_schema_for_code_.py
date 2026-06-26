"""update input and output schema for code builder and deployer

Revision ID: aeaf145a9a65
Revises: 0287d6e5a1a1
Create Date: 2026-06-15 14:23:04.599821

Updates the runtime column for codebuilder-009 and deployer-010.
  - http_config is read dynamically from migrations/seed_data/{APP_ENV}/agents.json
    so the correct env base_url is always used.
  - input_schema and output_schema are hardcoded inline (new GitHub-based schemas).
  - downgrade restores full runtime from seed data (original state).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "aeaf145a9a65"
down_revision: Union[str, None] = "0287d6e5a1a1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# New schemas (hardcoded -- same across all envs)
# ---------------------------------------------------------------------------

_NEW_CODEBUILDER_INPUT: dict[str, Any] = {
    "product_requirements": {
        "type": "string",
        "required": True,
        "description": "Required text describing the application or feature to build",
    },
    "project_name": {
        "type": "string",
        "required": False,
        "description": "Optional project/repository folder name, for example inventory-app",
    },
    "files": {
        "type": "array",
        "required": False,
        "description": "Optional multipart file attachments with additional supporting docs such as architecture.pdf or requirements.docx",
    },
    "figma_url": {
        "type": "string",
        "required": False,
        "description": "Optional Figma design URL. When provided, the agent fetches the Figma design and builds the UI from it. When omitted, the agent uses its own creativity and applies its own CSS styling.",
    },
    "figma_page_name": {
        "type": "string",
        "required": False,
        "description": "Optional Figma page name to build from. Only used together with figma_url and has no effect without it. Defaults to the first page when not specified, but it should be provided for accurate results.",
    },
}

_NEW_CODEBUILDER_OUTPUT: dict[str, Any] = {
    "success": {"type": "boolean", "display": True, "description": "Whether the build completed successfully"},
    "build_number": {"type": "string", "display": True, "description": "Unique build identifier"},
    "project_name": {"type": "string", "display": True, "description": "Project folder name used for the build"},
    "description": {"type": "string", "display": True, "description": "Build description text"},
    "s3_path": {"type": "string", "display": True, "description": "Full S3 URI to the build artifact"},
    "presigned_url": {"type": "string", "display": True, "description": "Pre-signed download URL for the build artifact"},
    "files_count": {"type": "integer", "display": True, "description": "Number of files in the build output"},
    "timestamp": {"type": "string", "display": True, "description": "ISO-8601 timestamp of build completion"},
    "error": {"type": "string", "display": True, "description": "Error message if the build failed, null on success"},
    "github_enabled": {"type": "boolean", "display": True, "description": "Whether GitHub integration was used"},
    "github_repo_url": {"type": "string", "display": True, "description": "GitHub repository URL"},
    "github_branch": {"type": "string", "display": True, "description": "GitHub branch name for this build"},
}

_NEW_DEPLOYER_INPUT: dict[str, Any] = {
    "github_branch": {
        "type": "string",
        "required": True,
        "description": "GitHub branch produced by the Code Builder step, for example feat/RIAI-1111-build-20260615061630-ab515e. Retrieved from the Code Builder response (github_branch field).",
    },
    "project_name": {
        "type": "string",
        "required": True,
        "description": "Project/repository folder name produced by the Code Builder step, for example fullstack-ab515e. Retrieved from the Code Builder response (project_name field).",
    },
}

_NEW_DEPLOYER_OUTPUT: dict[str, Any] = {
    "success": {"type": "boolean", "display": True, "description": "Whether the deployment completed successfully"},
    "app_url": {"type": "string", "display": True, "description": "Live application URL after deployment, for example https://devops18-codegen-apps.riai-le.accenture.com/danish/fullstack-4a7fd9"},
    "build_id": {"type": "string", "display": True, "description": "CI/CD pipeline run identifier for the deployment"},
    "deployed_url": {"type": "string", "display": True, "description": "GitHub Actions run URL for the deployment pipeline, for example https://github.com/Accenture-NEU/312826_ci-cd/actions/runs/27422327755"},
    "error": {"type": "string", "display": True, "description": "Error message if deployment failed, null on success"},
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_app_env() -> str:
    app_env = os.environ.get("APP_ENV")
    if not app_env:
        raise RuntimeError(
            "APP_ENV environment variable is required to run this migration "
            "(valid values: dev01, demo01, demo02, uat01, perf01)"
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


# ---------------------------------------------------------------------------
# Upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    """
    For each target agent:
      1. Read the current runtime from seed data (carries the env-specific http_config).
      2. Replace input_schema and output_schema with the new hardcoded values.
      3. Write the merged runtime back to agent_registry.
    """
    app_env = _require_app_env()
    bind = op.get_bind()
    agents = _load_seed_agents(app_env)

    # codebuilder-009
    cb_runtime = _get_agent_runtime(agents, "codebuilder-009")
    cb_runtime["input_schema"] = _NEW_CODEBUILDER_INPUT
    cb_runtime["output_schema"] = _NEW_CODEBUILDER_OUTPUT
    _update_runtime(bind, "codebuilder-009", cb_runtime)

    # deployer-010
    dep_runtime = _get_agent_runtime(agents, "deployer-010")
    dep_runtime["input_schema"] = _NEW_DEPLOYER_INPUT
    dep_runtime["output_schema"] = _NEW_DEPLOYER_OUTPUT
    _update_runtime(bind, "deployer-010", dep_runtime)


# ---------------------------------------------------------------------------
# Downgrade
# ---------------------------------------------------------------------------

def downgrade() -> None:
    """
    Restore each agent runtime to the exact state in seed data
    (original http_config + original input_schema + original output_schema).
    """
    app_env = _require_app_env()
    bind = op.get_bind()
    agents = _load_seed_agents(app_env)

    _update_runtime(bind, "codebuilder-009", _get_agent_runtime(agents, "codebuilder-009"))
    _update_runtime(bind, "deployer-010", _get_agent_runtime(agents, "deployer-010"))
