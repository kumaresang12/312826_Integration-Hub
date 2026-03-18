"""
Tenant configuration model with LiteLLM and MCP server details
"""

from pydantic import BaseModel, Field, model_validator
from typing import Dict, Optional, List


# ---------------------------------------------------------------------------
# Scoring weights model
# ---------------------------------------------------------------------------

class ScoringWeights(BaseModel):
    """
    Configurable weights for agent matching scoring criteria.

    Each weight is a float between 0.0 and 1.0 representing the relative
    importance of that criterion during agent selection.  All weights **must**
    sum to 1.0 (100%).

    The criteria map to specific agent schema fields:

    +---------------------------------+--------------------------------------------+
    | Weight key                      | Agent field evaluated                      |
    +---------------------------------+--------------------------------------------+
    | skill_relevance                 | agent.skills                               |
    | input_mode_compatibility        | agent.supported_input_modes                |
    | output_mode_compatibility       | agent.supported_output_modes               |
    | capability_fit                  | agent.agent_card.capabilities              |
    | provider_fit                    | agent.provider, agent.agent_type           |
    | industry_alignment              | agent.industry                             |
    | overall_alignment               | agent.description, agent.tags (holistic)   |
    +---------------------------------+--------------------------------------------+
    """

    skill_relevance: float = Field(
        default=0.30,
        ge=0.0,
        le=1.0,
        description="Weight for matching agent skills to step requirements (agent.skills)",
    )
    input_mode_compatibility: float = Field(
        default=0.15,
        ge=0.0,
        le=1.0,
        description="Weight for matching agent supported input modes (agent.supported_input_modes)",
    )
    output_mode_compatibility: float = Field(
        default=0.15,
        ge=0.0,
        le=1.0,
        description="Weight for matching agent supported output modes (agent.supported_output_modes)",
    )
    capability_fit: float = Field(
        default=0.10,
        ge=0.0,
        le=1.0,
        description=(
            "Weight for matching agent capabilities — streaming, push notifications, "
            "state history (agent.agent_card.capabilities)"
        ),
    )
    provider_fit: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Weight for matching agent provider/platform to step requirements (agent.provider)",
    )
    industry_alignment: float = Field(
        default=0.10,
        ge=0.0,
        le=1.0,
        description="Weight for matching agent industry specialization to workflow domain (agent.industry)",
    )
    overall_alignment: float = Field(
        default=0.15,
        ge=0.0,
        le=1.0,
        description=(
            "Weight for holistic step-agent alignment based on description and tags "
            "(agent.description, agent.tags)"
        ),
    )

    # ------------------------------------------------------------------
    # Validation: weights must sum to 1.0
    # ------------------------------------------------------------------

    @model_validator(mode="after")
    def validate_weights_sum_to_one(self) -> "ScoringWeights":
        """Ensure all scoring weights sum to exactly 1.0 (100%)."""
        weight_values: Dict[str, float] = {
            "skill_relevance": self.skill_relevance,
            "input_mode_compatibility": self.input_mode_compatibility,
            "output_mode_compatibility": self.output_mode_compatibility,
            "capability_fit": self.capability_fit,
            "provider_fit": self.provider_fit,
            "industry_alignment": self.industry_alignment,
            "overall_alignment": self.overall_alignment,
        }
        total = sum(weight_values.values())
        if not (0.999 <= total <= 1.001):
            breakdown = ", ".join(f"{k}={v}" for k, v in weight_values.items())
            raise ValueError(
                f"Scoring weights must sum to 1.0 (100%). "
                f"Current sum: {total:.4f}. Weights: {breakdown}"
            )
        return self

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Tenant configuration
# ---------------------------------------------------------------------------

class TenantConfig(BaseModel):
    """Tenant configuration with LiteLLM and MCP servers"""
    tenant_id: str = Field(..., description="Tenant identifier")
    tenant_name: str = Field(..., description="Tenant name")
    litellm_proxy_url: str = Field(..., description="LiteLLM proxy URL")
    litellm_api_key: Optional[str] = Field(None, description="API key for proxy")
    mcp_server_urls: List[str] = Field(default_factory=list, description="List of MCP server URLs")
    enable_fallback_agent: bool = Field(default=True, description="Enable fallback agent for unmatched steps")
    fallback_agent_id: Optional[str] = Field(None, description="Agent ID to use as fallback (if enable_fallback_agent is True)")
    
    # Secondary agents configuration (RIAI-A2A)
    enable_secondary_agents: bool = Field(default=True, description="Include secondary agent options in workflow matches")
    max_secondary_agents: int = Field(default=3, description="Maximum number of secondary agents to include per step")

    # Agent matching scoring weights
    scoring_weights: ScoringWeights = Field(
        default_factory=ScoringWeights,
        description=(
            "Configurable weights for agent matching scoring criteria. "
            "Each weight maps to a specific agent schema field. "
            "All weights must sum to 1.0 (100%)."
        ),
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

    class Config:
        from_attributes = True