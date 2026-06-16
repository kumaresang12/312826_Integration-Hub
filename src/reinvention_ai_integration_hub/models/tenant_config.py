"""
Tenant configuration model with LiteLLM and MCP server details
"""

from pydantic import BaseModel, Field
from typing import Any, Optional, List


class AskModeConfig(BaseModel):
    """Per-tenant configuration for Ask Mode source routing."""

    enabled: bool = Field(default=True, description="Enable Ask Mode for this tenant")
    general_source: str = Field(
        default="LLM",
        description=(
            "Source label for general questions. "
            "Emitted as journey_source eventSource for non-workflow ask-mode answers."
        ),
    )
    workflow_source: str = Field(
        default="temporal",
        description=(
            "Source for workflow-execution questions. "
            "Used as journey_source eventSource and workflow ask-mode data backend."
        ),
    )


class WorkflowAskModeConfig(BaseModel):
    """
    Per-tenant configuration for Workflow Ask Mode.

    Controls how the Journey Builder fetches execution context when
    workflow_ask_mode=True is set in a chat completion request.

    source_type selects the data backend:
      "temporal"     — default; calls GET /v1/journeys/{id}/context on the
                       execution service (backed by Temporal workflow state).
      "postgresql"   — future; query a relational DB for archived results.
      "s3"           — future; read execution snapshots from object storage.
      "elasticsearch"— future; search indexed execution events.

    source_config passes source-specific settings (connection strings, bucket
    names, etc.) to the chosen source implementation.
    """

    enabled: bool = Field(default=True, description="Enable Workflow Ask Mode")
    source_type: str = Field(
        default="temporal",
        description="Data source for workflow context: 'temporal' (default) or future types",
    )
    source_config: dict[str, Any] = Field(
        default_factory=dict,
        description="Source-specific settings (e.g. DB URL, S3 bucket)",
    )
    model: Optional[str] = Field(
        default=None,
        description="Override model for workflow Q&A (falls back to tenant default)",
    )
    max_context_chars: int = Field(
        default=8000,
        description="Max characters of workflow context to inject into the LLM prompt",
    )


class LlmCacheConfig(BaseModel):
    """Single nested configuration object for tenant LLM cache settings."""

    semantic_cache_embedding_model: Optional[str] = Field(
        default=None,
        description="Optional tenant override for semantic cache embedding model",
    )
    LOG_LEVEL: Optional[str] = Field(
        default=None,
        description="Optional tenant override for service log level",
    )

    LLM_CACHE_ENABLED: Optional[bool] = Field(
        default=None,
        description="Enable/disable exact LLM cache for this tenant",
    )
    LLM_SEMANTIC_CACHE_ENABLED: Optional[bool] = Field(
        default=None,
        description="Enable/disable semantic LLM cache for this tenant",
    )
    LLM_SEMANTIC_CACHE_INDEX: Optional[str] = Field(
        default=None,
        description="Semantic cache index name",
    )
    LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD: Optional[float] = Field(
        default=None,
        description="Max vector distance accepted for semantic cache hit",
    )
    LLM_SEMANTIC_CACHE_MIN_TEXT_LEN: Optional[int] = Field(
        default=None,
        description="Minimum text length eligible for semantic cache",
    )
    LLM_SEMANTIC_DEBUG_TOP_K: Optional[int] = Field(
        default=None,
        description="Top-K semantic candidates to inspect in debug mode",
    )
    LLM_SEMANTIC_EMBEDDING_TIMEOUT_SECONDS: Optional[int] = Field(
        default=None,
        description="Embedding request timeout in seconds",
    )
    LLM_CACHE_TTL_SECONDS: Optional[int] = Field(
        default=None,
        description="TTL for cached entries in seconds",
    )
    REDIS_URL: Optional[str] = Field(
        default=None,
        description="Tenant-scoped Redis connection URL override",
    )
    LLM_CACHE_KEY_PREFIX: Optional[str] = Field(
        default=None,
        description="Prefix used for tenant cache keys",
    )
    LLM_SEMANTIC_EMBEDDING_DIMS: Optional[int] = Field(
        default=None,
        description="Embedding dimensions override; 0 means auto-detect",
    )
    LLM_SEMANTIC_EMBEDDING_MAX_CHARS: Optional[int] = Field(
        default=None,
        description="Maximum characters sent for embedding",
    )
    LLM_SEMANTIC_RERANK_ENABLED: Optional[bool] = Field(
        default=None,
        description="Enable/disable LLM reranking over semantic cache candidates",
    )
    LLM_SEMANTIC_RERANK_MODEL: Optional[str] = Field(
        default=None,
        description="Model used for semantic cache reranking",
    )
    LLM_SEMANTIC_RERANK_TOP_K: Optional[int] = Field(
        default=None,
        description="Maximum candidate count passed to LLM reranker",
    )
    LLM_SEMANTIC_RERANK_TIMEOUT_SECONDS: Optional[int] = Field(
        default=None,
        description="Timeout in seconds for semantic rerank LLM call",
    )


class TenantConfig(BaseModel):
    """Tenant configuration with LiteLLM and MCP servers"""
    tenant_id: str = Field(..., description="Tenant identifier")
    tenant_name: str = Field(..., description="Tenant name")
    litellm_proxy_url: str = Field(..., description="LiteLLM proxy URL")
    litellm_api_key: Optional[str] = Field(None, description="API key for proxy")
    # Legacy top-level fields retained for backwards compatibility.
    semantic_cache_embedding_model: Optional[str] = Field(
        default=None,
        description="Optional tenant override for semantic cache embedding model",
    )
    llm_cache_config: Optional[LlmCacheConfig] = Field(
        default=None,
        description="Single nested object for all LLM cache settings",
    )
    LOG_LEVEL: Optional[str] = Field(
        default=None,
        description="Optional tenant override for service log level",
    )
    # Legacy top-level cache fields retained for backwards compatibility.
    LLM_CACHE_ENABLED: Optional[bool] = Field(
        default=None,
        description="Enable/disable exact LLM cache for this tenant",
    )
    LLM_SEMANTIC_CACHE_ENABLED: Optional[bool] = Field(
        default=None,
        description="Enable/disable semantic LLM cache for this tenant",
    )
    LLM_SEMANTIC_CACHE_INDEX: Optional[str] = Field(
        default=None,
        description="Semantic cache index name",
    )
    LLM_SEMANTIC_CACHE_DISTANCE_THRESHOLD: Optional[float] = Field(
        default=None,
        description="Max vector distance accepted for semantic cache hit",
    )
    LLM_SEMANTIC_CACHE_MIN_TEXT_LEN: Optional[int] = Field(
        default=None,
        description="Minimum text length eligible for semantic cache",
    )
    LLM_SEMANTIC_DEBUG_TOP_K: Optional[int] = Field(
        default=None,
        description="Top-K semantic candidates to inspect in debug mode",
    )
    LLM_SEMANTIC_EMBEDDING_TIMEOUT_SECONDS: Optional[int] = Field(
        default=None,
        description="Embedding request timeout in seconds",
    )
    LLM_CACHE_TTL_SECONDS: Optional[int] = Field(
        default=None,
        description="TTL for cached entries in seconds",
    )
    REDIS_URL: Optional[str] = Field(
        default=None,
        description="Tenant-scoped Redis connection URL override",
    )
    LLM_CACHE_KEY_PREFIX: Optional[str] = Field(
        default=None,
        description="Prefix used for tenant cache keys",
    )
    LLM_SEMANTIC_EMBEDDING_DIMS: Optional[int] = Field(
        default=None,
        description="Embedding dimensions override; 0 means auto-detect",
    )
    LLM_SEMANTIC_EMBEDDING_MAX_CHARS: Optional[int] = Field(
        default=None,
        description="Maximum characters sent for embedding",
    )
    LLM_SEMANTIC_RERANK_ENABLED: Optional[bool] = Field(
        default=None,
        description="Enable/disable LLM reranking over semantic cache candidates",
    )
    LLM_SEMANTIC_RERANK_MODEL: Optional[str] = Field(
        default=None,
        description="Model used for semantic cache reranking",
    )
    LLM_SEMANTIC_RERANK_TOP_K: Optional[int] = Field(
        default=None,
        description="Maximum candidate count passed to LLM reranker",
    )
    LLM_SEMANTIC_RERANK_TIMEOUT_SECONDS: Optional[int] = Field(
        default=None,
        description="Timeout in seconds for semantic rerank LLM call",
    )
    mcp_server_urls: List[str] = Field(
        default_factory=list,
        description=(
            "List of MCP server IDs (UUIDs) that this tenant is allowed to use. "
            "When non-empty, only tools belonging to these servers are injected "
            "into LLM payloads. An empty list means all discovered tools are available. "
            "(Field retains its legacy name for DB-column compatibility.)"
        ),
    )
    mcp_allowed_tools: List[str] = Field(
        default_factory=list,
        description=(
            "Optional allowlist of specific MCP tool names for this tenant. "
            "When non-empty, only tools whose name appears in this list are used, "
            "even if their server is in mcp_server_urls. "
            "An empty list means no tool-level restriction (all server-allowed tools are available)."
        ),
    )
    enable_fallback_agent: bool = Field(default=True, description="Enable fallback agent for unmatched steps")
    fallback_agent_id: Optional[str] = Field(None, description="Agent ID to use as fallback (if enable_fallback_agent is True)")
    
    # Secondary agents configuration (RIAI-A2A)
    enable_secondary_agents: bool = Field(default=True, description="Include secondary agent options in workflow matches")
    max_secondary_agents: int = Field(default=3, description="Maximum number of secondary agents to include per step")

    # Agentic workflow settings (RIAI-937)
    max_agentic_iterations: int = Field(
        default=10, description="Max tool execution loop iterations"
    )
    agentic_mode_enabled: bool = Field(default=True, description="Enable agentic orchestration")
    tools_requiring_approval: list[str] = Field(
        default_factory=lambda: ["journey.run", "journey.delete", "email.send"],
        description="Tool names that require user approval before execution",
    )

    # Model selection (RIAI-2581)
    # When set, only these model IDs are served by GET /v1/models and accepted
    # for generation. None = fall back to whatever the LiteLLM proxy exposes.
    allowed_models: Optional[List[str]] = Field(
        default=None,
        description="Tenant-level model allowlist. None = use LiteLLM proxy list.",
    )

    # Workflow Ask Mode — Q&A on executed workflows using Temporal data (or future sources)
    workflow_ask_mode_config: Optional[WorkflowAskModeConfig] = Field(
        default=None,
        description="Configuration for Workflow Ask Mode (source type, model, limits)",
    )

    # Ask Mode — configurable source routing for general vs workflow questions
    ask_mode_config: Optional[AskModeConfig] = Field(
        default=None,
        description="Configuration for Ask Mode source routing (general_source, workflow_source)",
    )

    class Config:
        from_attributes = True