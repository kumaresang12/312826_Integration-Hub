"""update deployer-010 output schema

Revision ID: a1b2c3d4e5f6
Revises: 7eff0a7aea13
Create Date: 2026-06-18 00:00:00.000000

Replaces the deployer-010 output_schema with a richer 14-field schema that
adds 'success', cloud-provider details, service/cluster info, health_check,
message, and status alongside the existing deployment fields.

Only output_schema is touched — http_config and input_schema (already updated
by aeaf145a9a65) are left unchanged via a surgical jsonb_set.

Downgrade restores the 4-field schema that was set by aeaf145a9a65.
"""

from __future__ import annotations

import json
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "7eff0a7aea13"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# New output schema — upgrade target (14 fields)
# ---------------------------------------------------------------------------

_NEW_DEPLOYER_OUTPUT: dict[str, Any] = {
    "success": {
        "type": "boolean",
        "display": True,
        "description": "Whether the deployment completed successfully",
    },
    "deployment_id": {
        "type": "string",
        "display": True,
        "description": "Unique deployment identifier",
    },
    "build_number": {
        "type": "string",
        "display": True,
        "description": "Build identifier that was deployed",
    },
    "cloud_provider": {
        "type": "string",
        "display": True,
        "description": "Cloud provider used for deployment",
    },
    "service_name": {
        "type": "string",
        "display": True,
        "description": "Deployed service or application name",
    },
    "cluster_name": {
        "type": "string",
        "display": True,
        "description": "Cluster name if applicable",
    },
    "task_definition": {
        "type": "string",
        "display": True,
        "description": "Task definition ARN if ECS-based",
    },
    "image_uri": {
        "type": "string",
        "display": True,
        "description": "Container image URI if applicable",
    },
    "app_url": {
        "type": "string",
        "display": True,
        "description": "Live application URL after deployment",
    },
    "status": {
        "type": "string",
        "display": True,
        "description": "Deployment status such as ACTIVE, FAILED",
    },
    "health_check": {
        "type": "string",
        "display": True,
        "description": "Post-deployment health check result",
    },
    "message": {
        "type": "string",
        "display": True,
        "description": "Deployment summary for display to the user",
    },
    "timestamp": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp of deployment completion",
    },
    "error": {
        "type": "string",
        "display": True,
        "description": "Error message if deployment failed, null on success",
    },
}


# ---------------------------------------------------------------------------
# Previous output schema — set by aeaf145a9a65 (downgrade target, 4 fields)
# ---------------------------------------------------------------------------

_PREV_DEPLOYER_OUTPUT: dict[str, Any] = {
    "success": {
        "type": "boolean",
        "display": True,
        "description": "Whether the deployment completed successfully",
    },
    "app_url": {
        "type": "string",
        "display": True,
        "description": "Live application URL after deployment, for example https://devops18-codegen-apps.riai-le.accenture.com/danish/fullstack-4a7fd9",
    },
    "build_id": {
        "type": "string",
        "display": True,
        "description": "CI/CD pipeline run identifier for the deployment",
    },
    "deployed_url": {
        "type": "string",
        "display": True,
        "description": "GitHub Actions run URL for the deployment pipeline, for example https://github.com/Accenture-NEU/312826_ci-cd/actions/runs/27422327755",
    },
    "error": {
        "type": "string",
        "display": True,
        "description": "Error message if deployment failed, null on success",
    },
}


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _update_output_schema(bind: Any, agent_id: str, output_schema: dict) -> None:
    """Surgically update only runtime->output_schema for the given agent.

    Uses jsonb_set so that http_config and input_schema within the runtime
    column are not touched.
    """
    stmt = sa.text(
        """
        UPDATE agent_registry
        SET runtime = jsonb_set(
            runtime,
            '{output_schema}',
            CAST(:output_schema AS jsonb),
            true
        )
        WHERE agent_id = :agent_id
        """
    )
    bind.execute(stmt, {"agent_id": agent_id, "output_schema": json.dumps(output_schema)})


# ---------------------------------------------------------------------------
# Upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    """Replace deployer-010 output_schema with the new 14-field schema."""
    bind = op.get_bind()
    _update_output_schema(bind, "deployer-010", _NEW_DEPLOYER_OUTPUT)


# ---------------------------------------------------------------------------
# Downgrade
# ---------------------------------------------------------------------------

def downgrade() -> None:
    """Restore deployer-010 output_schema to the 4-field schema set by aeaf145a9a65."""
    bind = op.get_bind()
    _update_output_schema(bind, "deployer-010", _PREV_DEPLOYER_OUTPUT)
