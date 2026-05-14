"""
Tenant configuration model with LiteLLM and MCP server details
"""

from pydantic import BaseModel, Field
from typing import Optional, List


class TenantConfig(BaseModel):
    """Tenant configuration with LiteLLM and MCP servers"""
    tenant_id: str = Field(..., description="Tenant identifier")
    tenant_name: str = Field(..., description="Tenant name")
    litellm_proxy_url: str = Field(..., description="LiteLLM proxy URL")
    litellm_api_key: Optional[str] = Field(None, description="API key for proxy")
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

    class Config:
        from_attributes = True