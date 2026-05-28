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
    mcp_server_urls: List[str] = Field(default_factory=list, description="List of MCP server URLs")
    enable_fallback_agent: bool = Field(default=True, description="Enable fallback agent for unmatched steps")
    fallback_agent_id: Optional[str] = Field(None, description="Agent ID to use as fallback (if enable_fallback_agent is True)")
    primary_agent_threshold: float = Field(default=0.9, description="Minimum score threshold for primary agent assignment (score >= threshold)")
    
    # Secondary agents configuration (RIAI-A2A)
    enable_secondary_agents: bool = Field(default=True, description="Include secondary agent options in workflow matches")
    max_secondary_agents: int = Field(default=3, description="Maximum number of secondary agents to include per step")
    excluded_agent_ids: List[str] = Field(
        default_factory=list,
        description="Agent IDs excluded from matching (never considered as primary/secondary)",
    )
    excluded_agent_names: List[str] = Field(
        default_factory=list,
        description="Agent names excluded from matching (case-insensitive)",
    )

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