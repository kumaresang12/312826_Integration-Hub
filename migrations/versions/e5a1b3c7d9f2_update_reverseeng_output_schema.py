"""update reverseeng-013 output schema to match agent response

Revision ID: e5a1b3c7d9f2
Revises: e5b2a7f3d1c6
Create Date: 2026-06-29 00:00:00.000000

Replaces the reverseeng-013 output_schema with the slim run-summary shape
(returned by the agent after s3/git_pr delivery). Removes plan, updated_at,
and per-stage result; adds result_url and expires_in.
"""

from __future__ import annotations

import json
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5a1b3c7d9f2"
down_revision: Union[str, None] = "e5b2a7f3d1c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_AGENT_ID = "reverseeng-013"

_NEW_OUTPUT_SCHEMA: dict[str, Any] = {
    "run_id": {
        "type": "string",
        "display": True,
        "description": "Unique identifier for this analysis run",
    },
    "mode": {
        "type": "string",
        "display": True,
        "description": "Analysis mode executed (e.g. full-analysis, reverse)",
    },
    "status": {
        "type": "string",
        "display": True,
        "description": "Pipeline execution status (completed, degraded, failed, running)",
    },
    "started_at": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp when the pipeline started",
    },
    "completed_at": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp when the pipeline completed",
    },
    "errors": {
        "type": "array",
        "display": True,
        "description": "List of errors encountered during pipeline execution, empty on success",
    },
    "degraded_reasons": {
        "type": "array",
        "display": True,
        "description": "List of stage names that completed in a degraded state (e.g. doc_synthesis, verification_critic)",
    },
    "output_results": {
        "type": "array",
        "display": True,
        "description": "Output delivery results for each configured target (s3, git_pr)",
        "items": {
            "type": "object",
            "properties": {
                "kind": {
                    "type": "string",
                    "description": "Output target type (s3 or git_pr)",
                },
                "ok": {
                    "type": "boolean",
                    "description": "Whether delivery to this target succeeded",
                },
                "location": {
                    "type": "string",
                    "description": "S3/MinIO URI (s3) or repository URL with branch (git_pr)",
                },
                "file_count": {
                    "type": "integer",
                    "description": "Number of files written to this target",
                },
                "detail": {
                    "type": "string",
                    "description": "Additional delivery detail or error message, null when none",
                },
                "branch": {
                    "type": "string",
                    "description": "Git branch pushed for git_pr targets, null for s3",
                },
                "commit_sha": {
                    "type": "string",
                    "description": "Commit SHA for git_pr targets, null for s3",
                },
                "pr_url": {
                    "type": "string",
                    "description": "Pull request URL when a PR was created, null otherwise",
                },
            },
        },
    },
    "result_url": {
        "type": "string",
        "display": True,
        "verbose": True,
        "description": "Pre-signed URL to download the full run result JSON from object storage",
    },
    "expires_in": {
        "type": "integer",
        "display": False,
        "description": "Seconds until the result_url pre-signed URL expires",
    },
}

# Output schema from c3f8a1d2e9b4 (before this migration).
_OLD_OUTPUT_SCHEMA: dict[str, Any] = {
    "run_id": {
        "type": "string",
        "display": True,
        "description": "Unique identifier for this analysis run",
    },
    "status": {
        "type": "string",
        "display": True,
        "description": "Pipeline execution status (completed, degraded, failed, running)",
    },
    "mode": {
        "type": "string",
        "display": True,
        "description": "Analysis mode executed (e.g. full-analysis, reverse)",
    },
    "plan": {
        "type": "object",
        "display": False,
        "description": "Execution plan listing the ordered pipeline stages",
    },
    "started_at": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp when the pipeline started",
    },
    "updated_at": {
        "type": "string",
        "display": False,
        "description": "ISO-8601 timestamp of the last status update",
    },
    "completed_at": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp when the pipeline completed",
    },
    "errors": {
        "type": "array",
        "display": True,
        "description": "List of errors encountered during pipeline execution, empty on success",
    },
    "degraded_reasons": {
        "type": "array",
        "display": True,
        "description": "List of stage names that completed in a degraded state (e.g. doc_synthesis, verification_critic)",
    },
    "output_results": {
        "type": "array",
        "display": True,
        "description": (
            "Output delivery results for each configured target. Each item has: "
            "kind (filesystem or git_pr), ok (boolean), location (local path or PR URL), "
            "file_count (integer), detail (string), branch (git branch for PR), "
            "commit_sha (string), pr_url (pull request URL)"
        ),
    },
    "result": {
        "type": "object",
        "display": True,
        "description": (
            "Per-stage pipeline results returned by the agent under the 'result' key. "
            "Contains ingestion, static_analysis, runtime_behavior, business_semantics, "
            "diagram_generation, doc_synthesis, and verification_critic sub-objects."
        ),
    },
}


def _read_runtime(bind: Any, agent_id: str) -> dict[str, Any]:
    row = bind.execute(
        sa.text("SELECT runtime FROM agent_registry WHERE agent_id = :agent_id"),
        {"agent_id": agent_id},
    ).fetchone()
    if row is None:
        raise RuntimeError(f"Agent {agent_id!r} not found in agent_registry")
    raw = row[0]
    if isinstance(raw, str):
        return json.loads(raw)
    return dict(raw)


def _write_runtime(bind: Any, agent_id: str, runtime: dict[str, Any]) -> None:
    bind.execute(
        sa.text(
            "UPDATE agent_registry "
            "SET runtime = CAST(:runtime AS jsonb) "
            "WHERE agent_id = :agent_id"
        ),
        {"agent_id": agent_id, "runtime": json.dumps(runtime)},
    )


def upgrade() -> None:
    bind = op.get_bind()
    runtime = _read_runtime(bind, _AGENT_ID)
    runtime["output_schema"] = _NEW_OUTPUT_SCHEMA
    _write_runtime(bind, _AGENT_ID, runtime)


def downgrade() -> None:
    bind = op.get_bind()
    runtime = _read_runtime(bind, _AGENT_ID)
    runtime["output_schema"] = _OLD_OUTPUT_SCHEMA
    _write_runtime(bind, _AGENT_ID, runtime)
