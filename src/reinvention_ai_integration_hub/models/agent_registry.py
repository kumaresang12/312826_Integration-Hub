"""
Agent Registry model with agent configuration and metadata
Compatible with LiteLLM A2A Gateway protocol
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class AgentType(str, Enum):
    """Agent type enumeration"""

    HYPERSCALAR = "hyperscalar"
    FRAMEWORK = "framework"
    A2A = "a2a"  # Native A2A protocol agents


class AgentProvider(str, Enum):
    """Agent provider enumeration"""

    AWS_BEDROCK = "aws_bedrock"
    AZURE_AI_FOUNDRY = "azure_ai_foundry"
    VERTEX_AI = "vertex_ai"  # Renamed from GCP_AGENT for LiteLLM alignment
    LANGGRAPH = "langgraph"
    CREWAI = "crewai"
    UNIVERSAL_PROVIDER = "universal_provider"
    # PI2 shortcut (UMP/RIAI-0000): UMP seeds its A2A agents (ump-refine, …) with
    # provider="ump". AgentProvider is really a hosting/runtime taxonomy
    # (bedrock/azure/vertex/langgraph/crewai/universal), so "ump" as a provider is
    # NOT the intended design — universal_provider (or fixing the UMP seed) would be
    # more idiomatic. Added so the seeded rows validate without an IH-side data
    # migration for the PI2 release. Revisit post-PI2. See UMP runbook §4.
    UMP = "ump"


class AgentProtocol(str, Enum):
    """Agent communication protocol"""

    HTTP = "http"
    A2A = "a2a"


class ManifestType(str, Enum):
    """Manifest type for agent upload"""

    MARKETPLACE = "marketplace"
    STANDARD = "standard"


class AuthType(str, Enum):
    """Authentication type enumeration"""

    API_KEY = "api_key"
    OAUTH = "oauth"
    IAM = "iam"
    NONE = "none"


class AgentSkill(BaseModel):
    """Agent skill/capability for A2A discovery"""

    id: str = Field(..., description="Unique skill identifier")
    name: str = Field(..., description="Human-readable skill name")
    description: Optional[str] = Field(None, description="Skill description")


class AgentCapabilities(BaseModel):
    """A2A Agent capabilities"""

    streaming: bool = Field(default=True, description="Whether streaming is supported")
    pushNotifications: bool = Field(
        default=False, description="Whether push notifications are supported"
    )
    stateTransitionHistory: bool = Field(
        default=False, description="Whether state history is maintained"
    )


class AgentCard(BaseModel):
    """A2A Protocol Agent Card - based on Google A2A specification"""

    name: str = Field(..., description="Agent name")
    description: Optional[str] = Field(None, description="Agent description")
    url: Optional[str] = Field(None, description="Agent URL")
    version: str = Field(default="1.0.0", description="Agent version")
    documentationUrl: Optional[str] = Field(None, description="Documentation URL")
    capabilities: Optional[AgentCapabilities] = Field(default_factory=AgentCapabilities)
    defaultInputModes: List[str] = Field(
        default=["text"], description="Supported input modes"
    )
    defaultOutputModes: List[str] = Field(
        default=["text"], description="Supported output modes"
    )


class RuntimeConfig(BaseModel):
    """Runtime configuration for agent execution"""

    type: str = Field(
        ..., description="Runtime type (e.g., aws_bedrock, universal_provider)"
    )
    protocol: str = Field(..., description="Protocol (e.g., http)")
    http_config: Optional[Dict[str, Any]] = Field(
        None, description="HTTP configuration"
    )
    input_schema: Optional[Dict[str, Any]] = Field(
        None, description="Input schema definition"
    )
    output_schema: Optional[Dict[str, Any]] = Field(
        None, description="Output schema definition"
    )


class AgentRegistry(BaseModel):
    """Agent Registry model with configuration and metadata"""

    # Core Identity
    agent_id: str = Field(..., description="Unique agent identifier")
    tenant_id: Optional[str] = Field(None, description="Tenant identifier for multi-tenancy")
    agent_name: str = Field(..., description="Agent name")
    display_name: Optional[str] = Field(None, description="Display name for UI")
    agent_type: AgentType = Field(
        ..., description="Type of agent (hyperscalar, framework, or a2a)"
    )
    provider: AgentProvider = Field(..., description="Provider name")
    url: Optional[str] = Field(None, description="Agent URL")
    protocol_version: Optional[str] = Field(None, description="Protocol version")

    # Agent Card (A2A Protocol)
    agent_card: Optional[Dict[str, Any]] = Field(
        None, description="A2A Agent Card with capabilities"
    )

    # Runtime Configuration
    runtime: Optional[Dict[str, Any]] = Field(None, description="Runtime configuration")

    # Capabilities & Skills
    skills: Optional[List[Dict[str, Any]]] = Field(
        None, description="Agent skills for A2A discovery"
    )
    supported_input_modes: Optional[List[str]] = Field(
        None, description="Supported input modes"
    )
    supported_output_modes: Optional[List[str]] = Field(
        None, description="Supported output modes"
    )

    # Metadata
    description: Optional[str] = Field(None, description="Description of the agent")
    version: str = Field(default="1.0.0", description="Agent version")
    tags: Optional[List[str]] = Field(None, description="Tags for categorization")
    dependencies: Optional[List[str]] = Field(
        default_factory=list,
        description="List of agent_ids that must be assigned to a preceding step before this agent can be used",
    )
    agent_metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Additional metadata"
    )
    marketplace_info: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Marketplace metadata"
    )

    # Status & Lifecycle
    status: Optional[str] = Field(default="active", description="Agent status")
    enabled: bool = Field(
        default=True, description="Whether the agent is enabled for agent matching"
    )
    is_active: bool = Field(default=True, description="Whether the agent is active")
    registered_at: Optional[datetime] = Field(
        None, description="Registration timestamp"
    )
    last_executed_at: Optional[datetime] = Field(
        None, description="Last execution timestamp"
    )
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")

    def get_protocol(self) -> AgentProtocol:
        """Resolve agent protocol from runtime config.

        Reads ``runtime.protocol`` (case-insensitive).  Returns
        ``AgentProtocol.HTTP`` when the value is blank, missing, or
        not a recognised protocol.
        """
        raw = ""
        if self.runtime and isinstance(self.runtime, dict):
            raw = str(self.runtime.get("protocol", "")).strip()
        if raw.upper() == AgentProtocol.A2A.value.upper():
            return AgentProtocol.A2A
        return AgentProtocol.HTTP

    class Config:
        from_attributes = True
        use_enum_values = True


class AgentRegistryCreate(BaseModel):
    """Model for creating a new agent in the registry"""

    # Core Identity
    agent_id: str = Field(..., description="Unique agent identifier")
    tenant_id: str = Field(..., description="Tenant identifier for multi-tenancy")
    agent_name: str = Field(..., description="Agent name")
    display_name: Optional[str] = Field(None, description="Display name for UI")
    agent_type: AgentType = Field(..., description="Type of agent")
    provider: AgentProvider = Field(..., description="Provider name")
    url: Optional[str] = Field(None, description="Agent URL")
    protocol_version: Optional[str] = Field(None, description="Protocol version")

    # Agent Card (A2A Protocol)
    agent_card: Optional[Dict[str, Any]] = Field(None, description="A2A Agent Card")

    # Runtime Configuration
    runtime: Optional[Dict[str, Any]] = Field(None, description="Runtime configuration")

    # Capabilities & Skills
    skills: Optional[List[Dict[str, Any]]] = Field(None, description="Agent skills")
    supported_input_modes: Optional[List[str]] = Field(
        default=["text"], description="Input modes"
    )
    supported_output_modes: Optional[List[str]] = Field(
        default=["text"], description="Output modes"
    )

    # Metadata
    description: Optional[str] = Field(None, description="Description of the agent")
    version: str = Field(default="1.0.0", description="Agent version")
    tags: Optional[List[str]] = Field(None, description="Tags for categorization")
    dependencies: Optional[List[str]] = Field(
        default_factory=list,
        description="List of agent_ids that must be assigned to a preceding step before this agent can be used",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Additional metadata"
    )
    marketplace_info: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Raw marketplace manifest (view/reference only, not used at execution)",
    )

    # Status
    status: Optional[str] = Field(default="active", description="Agent status")
    enabled: bool = Field(
        default=True, description="Whether the agent is enabled for agent matching"
    )
    is_active: bool = Field(default=True, description="Whether the agent is active")
    registered_at: Optional[datetime] = Field(
        None, description="Registration timestamp"
    )

    class Config:
        use_enum_values = True


class AgentRegistryUpdate(BaseModel):
    """Model for updating an existing agent in the registry"""

    # Core Identity (optional updates)
    tenant_id: Optional[str] = Field(None, description="Tenant identifier for multi-tenancy")
    agent_name: Optional[str] = Field(None, description="Agent name")
    display_name: Optional[str] = Field(None, description="Display name for UI")
    agent_type: Optional[AgentType] = Field(None, description="Type of agent")
    provider: Optional[AgentProvider] = Field(None, description="Provider name")
    url: Optional[str] = Field(None, description="Agent URL")
    protocol_version: Optional[str] = Field(None, description="Protocol version")

    # Agent Card (A2A Protocol)
    agent_card: Optional[Dict[str, Any]] = Field(None, description="A2A Agent Card")

    # Runtime Configuration
    runtime: Optional[Dict[str, Any]] = Field(None, description="Runtime configuration")

    # Capabilities & Skills
    skills: Optional[List[Dict[str, Any]]] = Field(None, description="Agent skills")
    supported_input_modes: Optional[List[str]] = Field(None, description="Input modes")
    supported_output_modes: Optional[List[str]] = Field(
        None, description="Output modes"
    )

    # Metadata
    description: Optional[str] = Field(None, description="Description of the agent")
    version: Optional[str] = Field(None, description="Agent version")
    tags: Optional[List[str]] = Field(None, description="Tags for categorization")
    dependencies: Optional[List[str]] = Field(
        None,
        description="List of agent_ids that must be assigned to a preceding step before this agent can be used",
    )
    agent_metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional metadata"
    )

    # Status
    status: Optional[str] = Field(None, description="Agent status")
    enabled: Optional[bool] = Field(
        None, description="Whether the agent is enabled for agent matching"
    )
    is_active: Optional[bool] = Field(None, description="Whether the agent is active")

    class Config:
        use_enum_values = True


class AgentUploadResponse(BaseModel):
    """Response model for agent upload/registration"""

    agent_id: str = Field(..., description="Registered agent identifier")
    agent_name: str = Field(..., description="Agent name")
    status: str = Field(..., description="Registration status")
    message: str = Field(..., description="Status message")
    agent_card_fetched: bool = Field(
        default=False, description="Whether agent card was fetched dynamically"
    )
