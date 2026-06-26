"""update reverseeng-013 input schema, output schema, timeout and enable agent

Revision ID: c3f8a1d2e9b4
Revises: b7a4c2d9e8f1
Create Date: 2026-06-21 00:00:00.000000

Reads the current runtime for reverseeng-013 directly from the DB, then
patches input_schema, output_schema, and http_config.timeout in-place before
writing the merged value back.  Sets enabled = true.
"""

from __future__ import annotations

import json
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c3f8a1d2e9b4"
down_revision: Union[str, None] = "b7a4c2d9e8f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_AGENT_ID = "reverseeng-013"

# ---------------------------------------------------------------------------
# New input_schema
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
        "default": 1800000,
        "description": "Maximum time in milliseconds to wait for pipeline completion",
    },
    "pushOutputDocs": {
        "type": "boolean",
        "required": True,
        "default": True,
        "description": "Whether to push generated documentation back to the repository",
    },
    "output_docs_branch": {
          "type": "string",
          "required": True,
          "description": "Branch where the generated documentation will be pushed . Must be a valid branch name."
        }
}

# ---------------------------------------------------------------------------
# New output_schema
# ---------------------------------------------------------------------------

_NEW_OUTPUT_SCHEMA: dict[str, Any] = {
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

# Timeout (seconds) to set in http_config
_NEW_TIMEOUT: int = 1500

# ---------------------------------------------------------------------------
# Old output_schema (from seed_data/dev01/agents.json before this migration)
# Used by downgrade() to restore the previous state.
# ---------------------------------------------------------------------------

_OLD_OUTPUT_SCHEMA: dict[str, Any] = {
    "runId": {
        "type": "string",
        "display": True,
        "description": "Unique identifier for this analysis run",
    },
    "status": {
        "type": "string",
        "display": True,
        "description": "Pipeline execution status (completed, failed, running)",
    },
    "mode": {
        "type": "string",
        "display": True,
        "description": "Analysis mode (e.g. reverse)",
    },
    "intent": {
        "type": "string",
        "display": True,
        "description": "Resolved documentation intent (e.g. functional-doc, full-analysis)",
    },
    "repoUrl": {
        "type": "string",
        "display": True,
        "description": "Repository URL that was analysed",
    },
    "source": {
        "type": "object",
        "display": True,
        "description": "Repository source details including provider type, branch, and authentication",
    },
    "startedAt": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp when the pipeline started",
    },
    "completedAt": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp when the pipeline completed",
    },
    "executionPlan": {
        "type": "array",
        "display": True,
        "description": "Ordered list of agent step names executed in the pipeline",
    },
    "steps": {
        "type": "array",
        "display": True,
        "description": "Detailed status of each pipeline step with timing (step, status, startedAt, completedAt)",
    },
    "outputDir": {
        "type": "string",
        "display": True,
        "description": "Local output directory path where run artifacts and markdown files are stored",
    },
    "markdownFiles": {
        "type": "array",
        "display": True,
        "description": "List of generated markdown documentation files with fileName, step, and downloadUrl",
    },
    "result": {
        "type": "object",
        "display": True,
        "description": "Full pipeline output containing per-stage results",
        "properties": {
            "ingestion": {
                "type": "object",
                "description": "Repository ingestion results including tech stack profile, module map, entry points, bounded contexts, architecture style, repo signals, and domain insights",
            },
            "staticAnalysis": {
                "type": "object",
                "description": "Static code analysis results including dependency graph, entity candidates, key modules, architectural patterns, LLM module annotations, LLM entity relationships, LLM code quality insights, and confidence notes",
            },
            "runtimeInference": {
                "type": "object",
                "description": "Runtime behaviour inference results including sequence flows, state transitions, exception handling, remediation notes, and confidence notes",
            },
            "businessSemantics": {
                "type": "object",
                "description": "Business semantics extraction including system purpose, capabilities by domain, actor mapping, LLM refined capabilities, LLM actor mapping, and LLM business rule interpretations",
            },
            "documentation": {
                "type": "object",
                "description": "Generated documentation including summary, sections array, and full documentationMarkdown",
            },
            "diagrams": {
                "type": "object",
                "description": "Generated diagrams including diagrams array (system-context, domain-model with mermaid), skippedDiagrams, and llmEnrichedDomainModel",
            },
            "critic": {
                "type": "object",
                "description": "Verification critic results including confidenceScore, issues, unsupportedClaims, contradictions, missingCoverage, and LLM quality assessments",
            },
        },
    },
    "artifacts": {
        "type": "object",
        "display": True,
        "description": "Raw per-stage artifacts mirroring result structure with ingestion, staticAnalysis, runtimeInference, businessSemantics, documentation, diagrams, and critic objects",
    },
    "critic": {
        "type": "object",
        "display": True,
        "description": "Top-level verification critic assessment with confidenceScore, issues, unsupportedClaims, contradictions, missingCoverage, and LLM semantic/consistency/remediation/quality assessments",
    },
    "errors": {
        "type": "array",
        "display": True,
        "description": "List of errors encountered during pipeline execution, empty on success",
    },
    "meta": {
        "type": "object",
        "display": False,
        "description": "Service metadata including service name and version",
    },
}

# Old input_schema — same as new (seed already had the source-object structure).
# Kept explicit so downgrade fully restores what was there before.
_OLD_INPUT_SCHEMA: dict[str, Any] = {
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

# Old timeout matches the seed value
_OLD_TIMEOUT: int = 900



# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read_runtime(bind: Any, agent_id: str) -> dict[str, Any]:
    """Read and return the current runtime JSONB from the DB."""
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


def _set_enabled(bind: Any, agent_id: str, enabled: bool) -> None:
    bind.execute(
        sa.text(
            "UPDATE agent_registry SET enabled = :enabled WHERE agent_id = :agent_id"
        ),
        {"agent_id": agent_id, "enabled": enabled},
    )


# ---------------------------------------------------------------------------
# Upgrade
# ---------------------------------------------------------------------------

def upgrade() -> None:
    """
    1. Read current runtime from DB.
    2. Replace input_schema and output_schema with the new definitions.
    3. Set http_config.timeout to _NEW_TIMEOUT.
    4. Write merged runtime back to agent_registry.
    5. Set enabled = true.
    """
    bind = op.get_bind()

    runtime = _read_runtime(bind, _AGENT_ID)
    runtime["input_schema"] = _NEW_INPUT_SCHEMA
    runtime["output_schema"] = _NEW_OUTPUT_SCHEMA
    if "http_config" in runtime:
        runtime["http_config"]["timeout"] = _NEW_TIMEOUT

    _write_runtime(bind, _AGENT_ID, runtime)
    _set_enabled(bind, _AGENT_ID, True)


# ---------------------------------------------------------------------------
# Downgrade
# ---------------------------------------------------------------------------

def downgrade() -> None:
    """
    Restore the output_schema and input_schema from seed_data/dev01/agents.json
    (the values that existed before this migration ran), reset timeout, and
    set enabled = false.
    """
    bind = op.get_bind()

    runtime = _read_runtime(bind, _AGENT_ID)
    runtime["input_schema"] = _OLD_INPUT_SCHEMA
    runtime["output_schema"] = _OLD_OUTPUT_SCHEMA
    if "http_config" in runtime:
        runtime["http_config"]["timeout"] = _OLD_TIMEOUT

    _write_runtime(bind, _AGENT_ID, runtime)
    _set_enabled(bind, _AGENT_ID, False)




