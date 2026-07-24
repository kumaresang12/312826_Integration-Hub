"""seed additional agents

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-23
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ADDITIONAL_AGENTS_JSON = """
[
    {
        "agent_id": "specwriter-015",
        "agent_name": "Specification Writer",
        "display_name": "Specification Writer",
        "agent_type": "framework",
        "provider": "aws_bedrock",
        "url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/specification/api/specification",
        "protocol_version": "1.0",
        "agent_card": {
            "name": "Specification Writer",
            "description": "Technical Specification Writer specializing in translating product requirements and Figma design summaries into structured technical specifications including user stories, functional requirements, key entities, and success criteria.",
            "provider": "AWS Bedrock",
            "url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/specification/api/specification",
            "version": "1.0.0",
            "documentationUrl": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/specification/docs",
            "model": {
                "name": "Claude 3.5 Sonnet",
                "version": "20241022",
                "type": "specification-model",
                "contextWindow": 200000,
                "maxOutputTokens": 8192,
                "supportedLanguages": [
                    "en"
                ]
            },
            "capabilities": {
                "streaming": true,
                "pushNotifications": false,
                "stateTransitionHistory": true
            },
            "authentication": {
                "schemes": [
                    "Bearer"
                ]
            },
            "pricing": {
                "model": "pay-per-use",
                "currency": "USD",
                "ratePerRequest": 0.001,
                "ratePerToken": 2e-05,
                "freeTrialAvailable": true
            },
            "industry": [
                "Technology",
                "Finance",
                "Healthcare",
                "Enterprise"
            ],
            "region": [
                "us-east-1",
                "us-west-2",
                "eu-west-1"
            ],
            "skills": [
                {
                    "id": "spec-generation",
                    "name": "Specification Generation",
                    "description": "Translate product requirements and Figma design summaries into structured technical specifications with user stories, functional requirements, and acceptance criteria.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text",
                        "file"
                    ],
                    "examples": [
                        "Generate feature specification from requirements",
                        "Create technical spec from Figma designs",
                        "Produce structured specification document"
                    ]
                },
                {
                    "id": "figma-analysis",
                    "name": "Figma Design Analysis",
                    "description": "Analyze Figma design files to extract UI flows, screen specifications, and interaction patterns for specification documents.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text",
                        "file"
                    ],
                    "examples": [
                        "Analyze Figma screens and generate specs",
                        "Extract user flows from design mockups",
                        "Map Figma frames to functional requirements"
                    ]
                },
                {
                    "id": "requirements-structuring",
                    "name": "Requirements Structuring",
                    "description": "Structure raw product requirements into formal specification format with prioritized user stories, entities, assumptions, and constraints.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text",
                        "file"
                    ],
                    "examples": [
                        "Structure requirements into user stories",
                        "Define key entities and relationships",
                        "Prioritize functional requirements"
                    ]
                }
            ],
            "defaultInputModes": [
                "text"
            ],
            "defaultOutputModes": [
                "text",
                "file"
            ]
        },
        "runtime": {
            "type": "aws_bedrock",
            "protocol": "http",
            "http_config": {
                "base_url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/specification",
                "endpoints": {
                    "execute": {
                        "path": "/api/specification"
                    }
                },
                "http_method": "POST",
                "headers": {
                    "Content-Type": "multipart/form-data",
                    "Accept": "application/json",
                    "X-API-KEY": "ihagentkey123"
                },
                "timeout": 620,
                "auth": {
                    "type": "api_key",
                    "api_key": "ihagentkey123"
                }
            },
            "input_schema": {
                "product_requirements": {
                    "type": "string",
                    "required": true,
                    "description": "Required text describing the product requirements for specification generation"
                },
                "project_name": {
                    "type": "string",
                    "required": false,
                    "description": "Optional project/repository folder name"
                },
                "files": {
                    "type": "array",
                    "required": false,
                    "description": "Optional multipart file attachments with additional supporting docs such as architecture.pdf or requirements.docx, Do not include URL"
                },
                "figma_url": {
                    "type": "string",
                    "required": false,
                    "description": "Optional Figma design URL. When provided, the agent fetches the Figma design and generates specifications from it."
                },
                "matched_frames": {
                    "type": "string",
                    "required": false,
                    "description": "JSON array of Figma frame_ids from the Figma Processor Agent, e.g. '[\"11877:1234\", \"11877:5678\"]'. Defaults to empty array when not provided."
                }
            },
            "output_schema": {
                "success": {
                    "type": "boolean",
                    "display": true,
                    "description": "Whether the specification generation completed successfully"
                },
                "build_id": {
                    "type": "string",
                    "display": true,
                    "description": "Unique build/specification identifier"
                },
                "result_url": {
                    "type": "string",
                    "display": true,
                    "verbose": true,
                    "description": "Pre-signed URL to download the full run result JSON from object storage"
                },
                "error": {
                    "type": "string",
                    "display": true,
                    "description": "Error message if the specification generation failed, null on success"
                }
            }
        },
        "skills": [
            {
                "id": "spec-generation",
                "name": "Specification Generation",
                "description": "Translate product requirements and Figma design summaries into structured technical specifications."
            },
            {
                "id": "figma-analysis",
                "name": "Figma Design Analysis",
                "description": "Analyze Figma design files to extract UI flows, screen specifications, and interaction patterns."
            },
            {
                "id": "requirements-structuring",
                "name": "Requirements Structuring",
                "description": "Structure raw product requirements into formal specification format with user stories, entities, and constraints."
            }
        ],
        "supported_input_modes": [
            "text"
        ],
        "supported_output_modes": [
            "text",
            "file"
        ],
        "description": "Technical Specification Writer that translates product requirements and Figma design summaries into structured technical specifications including user stories, functional requirements, key entities, and success criteria.",
        "version": "1.0.0",
        "tags": [
            "specification",
            "requirements",
            "figma-analysis",
            "technical-writing",
            "user-stories",
            "functional-requirements"
        ],
        "metadata": {},
        "status": "active",
        "registered_at": "2026-06-29T10:00:00.000000+00:00",
        "last_executed_at": null,
        "is_active": true,
        "enabled": true,
        "tenant_id": "ihtenant1"
    },
    {
        "agent_id": "contract-architect-017",
        "agent_name": "Contract Architect",
        "display_name": "Contract Architect",
        "agent_type": "framework",
        "provider": "aws_bedrock",
        "url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/solution-architect/api/contract",
        "protocol_version": "1.0",
        "agent_card": {
            "name": "Contract Architect",
            "description": "API Contract Architect specializing in defining system-level design, generating OpenAPI specifications, and producing core data models and schema definitions from upstream specification outputs.",
            "provider": "AWS Bedrock",
            "url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/solution-architect/api/contract",
            "version": "1.0.0",
            "documentationUrl": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/solution-architect/docs",
            "model": {
                "name": "Claude 3.5 Sonnet",
                "version": "20241022",
                "type": "contract-model",
                "contextWindow": 200000,
                "maxOutputTokens": 8192,
                "supportedLanguages": [
                    "en"
                ]
            },
            "capabilities": {
                "streaming": true,
                "pushNotifications": false,
                "stateTransitionHistory": true
            },
            "authentication": {
                "schemes": [
                    "Bearer"
                ]
            },
            "pricing": {
                "model": "pay-per-use",
                "currency": "USD",
                "ratePerRequest": 0.001,
                "ratePerToken": 2e-05,
                "freeTrialAvailable": true
            },
            "industry": [
                "Technology",
                "Finance",
                "Healthcare",
                "Enterprise"
            ],
            "region": [
                "us-east-1",
                "us-west-2",
                "eu-west-1"
            ],
            "skills": [
                {
                    "id": "openapi-generation",
                    "name": "OpenAPI Contract Generation",
                    "description": "Generate full OpenAPI specification documents from upstream feature specifications and development plans.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text",
                        "file"
                    ],
                    "examples": [
                        "Generate openapi.json from feature spec",
                        "Create API contracts from specifications",
                        "Produce OpenAPI document with all paths"
                    ]
                },
                {
                    "id": "data-model-design",
                    "name": "Data Model & Schema Design",
                    "description": "Define core data models, entity schemas, and relationships for the application architecture.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text",
                        "file"
                    ],
                    "examples": [
                        "Define data models from specification",
                        "Create schema definitions for entities",
                        "Design database schema from requirements"
                    ]
                },
                {
                    "id": "contract-validation",
                    "name": "Contract Validation & Consistency",
                    "description": "Validate API contracts for completeness, consistency, and alignment with upstream specifications.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text",
                        "file"
                    ],
                    "examples": [
                        "Validate contract against specification",
                        "Check API path coverage",
                        "Verify schema consistency"
                    ]
                }
            ],
            "defaultInputModes": [
                "text"
            ],
            "defaultOutputModes": [
                "text",
                "file"
            ]
        },
        "runtime": {
            "type": "aws_bedrock",
            "protocol": "http",
            "http_config": {
                "base_url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/solution-architect",
                "endpoints": {
                    "execute": {
                        "path": "/api/contract"
                    }
                },
                "http_method": "POST",
                "headers": {
                    "Content-Type": "multipart/form-data",
                    "Accept": "application/json",
                    "X-API-KEY": "ihagentkey123"
                },
                "timeout": 620,
                "auth": {
                    "type": "api_key",
                    "api_key": "ihagentkey123"
                }
            },
            "input_schema": {
                "build_id": {
                    "type": "string",
                    "required": true,
                    "description": "The build_id from the upstream Specification/Planner step output"
                }
            },
            "output_schema": {
                "success": {
                    "type": "boolean",
                    "display": true,
                    "description": "Whether the contract generation completed successfully"
                },
                "build_id": {
                    "type": "string",
                    "display": true,
                    "description": "Build identifier carried forward from upstream steps"
                },
                "result_url": {
                    "type": "string",
                    "display": true,
                    "verbose": true,
                    "description": "Pre-signed URL to download the full run result JSON from object storage"
                },
                "error": {
                    "type": "string",
                    "display": true,
                    "description": "Error message if contract generation failed, null on success"
                }
            }
        },
        "skills": [
            {
                "id": "openapi-generation",
                "name": "OpenAPI Contract Generation",
                "description": "Generate full OpenAPI specification documents from upstream feature specifications."
            },
            {
                "id": "data-model-design",
                "name": "Data Model & Schema Design",
                "description": "Define core data models, entity schemas, and relationships for application architecture."
            },
            {
                "id": "contract-validation",
                "name": "Contract Validation & Consistency",
                "description": "Validate API contracts for completeness and alignment with specifications."
            }
        ],
        "supported_input_modes": [
            "text"
        ],
        "supported_output_modes": [
            "text",
            "file"
        ],
        "description": "API Contract Architect that defines system-level design, generates OpenAPI specifications (openapi.json), and produces core data models and schema definitions from upstream specification outputs.",
        "version": "1.0.0",
        "tags": [
            "openapi",
            "contract",
            "api-design",
            "data-models",
            "schema-design",
            "architecture"
        ],
        "metadata": {},
        "status": "active",
        "registered_at": "2026-07-01T10:00:00.000000+00:00",
        "last_executed_at": null,
        "is_active": true,
        "enabled": true,
        "tenant_id": "ihtenant1"
    },
    {
        "agent_id": "figma-processor-018",
        "agent_name": "Figma Processor",
        "display_name": "Figma Processor",
        "agent_type": "framework",
        "provider": "aws_bedrock",
        "url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/figma-processor/api/process",
        "protocol_version": "1.0",
        "agent_card": {
            "name": "Figma Processor",
            "description": "Figma Design Processor that analyses Figma design URLs, extracts relevant frames matching the product requirements, and produces a list of matched frame IDs for downstream specification and build agents.",
            "provider": "AWS Bedrock",
            "url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/figma-processor/api/process",
            "version": "1.0.0",
            "documentationUrl": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/figma-processor/docs",
            "model": {
                "name": "Claude 3.5 Sonnet",
                "version": "20241022",
                "type": "figma-processor-model",
                "contextWindow": 200000,
                "maxOutputTokens": 8192,
                "supportedLanguages": [
                    "en"
                ]
            },
            "capabilities": {
                "streaming": true,
                "pushNotifications": false,
                "stateTransitionHistory": true
            },
            "authentication": {
                "schemes": [
                    "Bearer"
                ]
            },
            "pricing": {
                "model": "pay-per-use",
                "currency": "USD",
                "ratePerRequest": 0.001,
                "ratePerToken": 2e-05,
                "freeTrialAvailable": true
            },
            "industry": [
                "Technology",
                "Finance",
                "Healthcare",
                "Enterprise"
            ],
            "region": [
                "us-east-1",
                "us-west-2",
                "eu-west-1"
            ],
            "skills": [
                {
                    "id": "figma-frame-extraction",
                    "name": "Figma Frame Extraction",
                    "description": "Analyse Figma design URLs and extract frames that match the provided product requirements.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text"
                    ],
                    "examples": [
                        "Extract matched frames from Figma design",
                        "Identify relevant Figma frames for requirements",
                        "Process Figma URL and return frame IDs"
                    ]
                },
                {
                    "id": "figma-design-analysis",
                    "name": "Figma Design Analysis",
                    "description": "Analyse Figma designs to understand screen layouts, components, and interaction flows for downstream processing.",
                    "inputModes": [
                        "text"
                    ],
                    "outputModes": [
                        "text"
                    ],
                    "examples": [
                        "Analyse Figma design structure",
                        "Identify UI components in design",
                        "Map design screens to requirements"
                    ]
                }
            ],
            "defaultInputModes": [
                "text"
            ],
            "defaultOutputModes": [
                "text"
            ]
        },
        "runtime": {
            "type": "aws_bedrock",
            "protocol": "http",
            "http_config": {
                "base_url": "https://dev01-ih-agents.riai-le.accenture.com/riai/agent/figma-processor",
                "endpoints": {
                    "execute": {
                        "path": "/api/process"
                    }
                },
                "http_method": "POST",
                "headers": {
                    "Content-Type": "multipart/form-data",
                    "Accept": "application/json",
                    "X-API-KEY": "ihagentkey123"
                },
                "timeout": 620,
                "auth": {
                    "type": "api_key",
                    "api_key": "ihagentkey123"
                }
            },
            "input_schema": {
                "product_requirements": {
                    "type": "string",
                    "required": true,
                    "description": "Text describing the product requirements to match against Figma frames"
                },
                "figma_url": {
                    "type": "string",
                    "required": true,
                    "description": "Figma design URL to process and extract frames from"
                },
                "project_name": {
                    "type": "string",
                    "required": false,
                    "description": "Optional project/repository folder name"
                }
            },
            "output_schema": {
                "success": {
                    "type": "boolean",
                    "display": true,
                    "description": "Whether the Figma processing completed successfully"
                },
                "message": {
                    "type": "string",
                    "display": true,
                    "description": "Status message describing the processing result"
                },
                "matched_frames": {
                    "type": "array",
                    "display": true,
                    "description": "List of Figma frame IDs that matched the product requirements, e.g. ['11877:1234', '11877:5678']"
                }
            }
        },
        "skills": [
            {
                "id": "figma-frame-extraction",
                "name": "Figma Frame Extraction",
                "description": "Analyse Figma design URLs and extract frames that match the provided product requirements."
            },
            {
                "id": "figma-design-analysis",
                "name": "Figma Design Analysis",
                "description": "Analyse Figma designs to understand screen layouts, components, and interaction flows."
            }
        ],
        "supported_input_modes": [
            "text"
        ],
        "supported_output_modes": [
            "text"
        ],
        "description": "Figma Design Processor that analyses Figma design URLs, extracts relevant frames matching product requirements, and produces matched frame IDs for downstream specification and build agents.",
        "version": "1.0.0",
        "tags": [
            "figma",
            "design-processing",
            "frame-extraction",
            "ui-analysis",
            "design-to-code"
        ],
        "metadata": {},
        "status": "active",
        "registered_at": "2026-07-03T10:00:00.000000+00:00",
        "last_executed_at": null,
        "is_active": true,
        "enabled": true,
        "tenant_id": "ihtenant1"
    }
]
"""

try:
    ADDITIONAL_AGENTS: list[dict[str, object]] = json.loads(ADDITIONAL_AGENTS_JSON)
except json.JSONDecodeError as exc:
    raise RuntimeError(
        "Invalid embedded JSON in 0003_seed_additional_agents.py for ADDITIONAL_AGENTS_JSON "
        f"at line {exc.lineno}, column {exc.colno}: {exc.msg}"
    ) from exc

CODEBUILDER_009_INPUT_SCHEMA = {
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

CODEBUILDER_009_OUTPUT_SCHEMA = {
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


def _parse_iso_datetime(value: object) -> datetime | None:
        if not value:
                return None
        if isinstance(value, datetime):
                return value
        if isinstance(value, str):
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
        return None


def upgrade() -> None:
    bind = op.get_bind()

    stmt = sa.text(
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

    for agent in ADDITIONAL_AGENTS:
        bind.execute(
            stmt,
            {
                "agent_id": agent["agent_id"],
                "tenant_id": agent.get("tenant_id", "default"),
                "agent_name": agent["agent_name"],
                "display_name": agent.get("display_name"),
                "agent_type": agent["agent_type"],
                "provider": agent["provider"],
                "url": agent.get("url"),
                "protocol_version": agent.get("protocol_version"),
                "agent_card": json.dumps(agent.get("agent_card", {})),
                "runtime": json.dumps(agent.get("runtime", {})),
                "skills": json.dumps(agent.get("skills", [])),
                "supported_input_modes": agent.get("supported_input_modes", []),
                "supported_output_modes": agent.get("supported_output_modes", []),
                "description": agent.get("description"),
                "version": agent.get("version", "1.0.0"),
                "tags": agent.get("tags", []),
                "dependencies": agent.get("dependencies", []),
                "agent_metadata": json.dumps(agent.get("metadata", {})),
                "marketplace_info": json.dumps(agent.get("marketplace_info", {})),
                "status": agent.get("status", "active"),
                "is_active": agent.get("is_active", True),
                "enabled": agent.get("enabled", True),
                "registered_at": _parse_iso_datetime(agent.get("registered_at")),
                "last_executed_at": _parse_iso_datetime(
                    agent.get("last_executed_at")
                ),
            },
        )

    # Keep codebuilder-009 runtime contract aligned with sample_agents.json.
    bind.execute(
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
            "input_schema": json.dumps(CODEBUILDER_009_INPUT_SCHEMA),
            "output_schema": json.dumps(CODEBUILDER_009_OUTPUT_SCHEMA),
        },
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text("DELETE FROM agent_registry WHERE agent_id = ANY(:agent_ids)"),
        {
            "agent_ids": [
                "specwriter-015",
                "contract-architect-017",
                "figma-processor-018",
            ]
        },
    )