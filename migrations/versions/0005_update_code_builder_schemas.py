"""update Code Builder input and output schemas

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-29
"""

from __future__ import annotations

import json
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


INPUT_SCHEMA = {
    "build_id": {
        "type": "string",
        "required": True,
        "description": "The build_id from the upstream step output",
    }
}

OUTPUT_SCHEMA = {
    "success": {
        "type": "boolean",
        "display": True,
        "description": "Whether the build completed successfully",
    },
    "build_id": {
        "type": "string",
        "display": True,
        "description": "Unique build identifier",
    },
    "project_name": {
        "type": "string",
        "display": True,
        "description": "Project folder name used for the build",
    },
    "description": {
        "type": "string",
        "display": True,
        "description": "Build description text",
    },
    "react_build_success": {
        "type": "boolean",
        "display": True,
        "description": "Whether the React frontend build succeeded",
    },
    "contract_issues": {
        "type": "array",
        "display": True,
        "description": "List of contract validation issues found during build",
    },
    "contract_paths": {
        "type": "integer",
        "display": True,
        "description": "Number of API contract paths implemented",
    },
    "files_count": {
        "type": "integer",
        "display": True,
        "description": "Number of files in the build output",
    },
    "timestamp": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp of build completion",
    },
    "error": {
        "type": "string",
        "display": True,
        "description": "Error message if the build failed, null on success",
    },
    "github_repo_url": {
        "type": "string",
        "display": True,
        "description": "GitHub repository URL",
    },
    "github_branch": {
        "type": "string",
        "display": True,
        "description": "GitHub branch name for this build",
    },
    "github_enabled": {
        "type": "boolean",
        "display": True,
        "description": "Whether GitHub integration was used",
    },
}

PREVIOUS_INPUT_SCHEMA = {
    "product_requirements": {
        "type": "string",
        "required": True,
        "description": "Required text describing the application or feature to build",
    },
    "figma_url": {
        "type": "string",
        "required": False,
        "description": "Optional Figma design URL. When provided, the agent fetches the Figma design and builds the UI from it. When omitted, the agent uses its own creativity and applies its own CSS styling.",
    },
    "project_name": {
        "type": "string",
        "required": False,
        "description": "Optional project/repository folder name, for example inventory-app",
    },
    "figma_page_name": {
        "type": "string",
        "required": False,
        "description": "Optional Figma page name to build from. Only used together with figma_url and has no effect without it. Defaults to the first page when not specified, but it should be provided for accurate results.",
    },
    "files": {
        "type": "array",
        "required": False,
        "description": "Optional multipart file attachments such as architecture.pdf or requirements.docx",
    },
}

PREVIOUS_OUTPUT_SCHEMA = {
    "error": {
        "type": "string",
        "display": True,
        "description": "Error message if the build failed, null on success",
    },
    "s3_path": {
        "type": "string",
        "display": True,
        "description": "Full S3 URI to the build artifact",
    },
    "success": {
        "type": "boolean",
        "display": True,
        "description": "Whether the build completed successfully",
    },
    "timestamp": {
        "type": "string",
        "display": True,
        "description": "ISO-8601 timestamp of build completion",
    },
    "description": {
        "type": "string",
        "display": True,
        "description": "Build description text",
    },
    "files_count": {
        "type": "integer",
        "display": True,
        "description": "Number of files in the build output",
    },
    "build_number": {
        "type": "string",
        "display": True,
        "description": "Unique build identifier",
    },
    "project_name": {
        "type": "string",
        "display": True,
        "description": "Project folder name used for the build",
    },
    "github_branch": {
        "type": "string",
        "display": True,
        "description": "GitHub branch name for this build",
    },
    "presigned_url": {
        "type": "string",
        "display": True,
        "description": "Pre-signed download URL for the build artifact",
    },
    "github_enabled": {
        "type": "boolean",
        "display": True,
        "description": "Whether GitHub integration was used",
    },
    "github_repo_url": {
        "type": "string",
        "display": True,
        "description": "GitHub repository URL",
    },
}


def _update_schemas(input_schema: dict, output_schema: dict) -> None:
    op.get_bind().execute(
        sa.text(
            """
            UPDATE agent_registry
            SET runtime = jsonb_set(
                jsonb_set(
                    COALESCE(runtime, '{}'::jsonb),
                    '{input_schema}',
                    CAST(:input_schema AS jsonb),
                    true
                ),
                '{output_schema}',
                CAST(:output_schema AS jsonb),
                true
            )
            WHERE agent_id = 'codebuilder-009'
            """
        ),
        {
            "input_schema": json.dumps(input_schema),
            "output_schema": json.dumps(output_schema),
        },
    )


def upgrade() -> None:
    _update_schemas(INPUT_SCHEMA, OUTPUT_SCHEMA)


def downgrade() -> None:
    _update_schemas(PREVIOUS_INPUT_SCHEMA, PREVIOUS_OUTPUT_SCHEMA)