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
    pushNotifications: bool = Field(default=False, description="Whether push notifications are supported")
    stateTransitionHistory: bool = Field(default=False, description="Whether state history is maintained")


class AgentCard(BaseModel):
    """A2A Protocol Agent Card - based on Google A2A specification"""
    name: str = Field(..., description="Agent name")
    description: Optional[str] = Field(None, description="Agent description")
    url: Optional[str] = Field(None, description="Agent URL")
    version: str = Field(default="1.0.0", description="Agent version")
    documentationUrl: Optional[str] = Field(None, description="Documentation URL")
    capabilities: Optional[AgentCapabilities] = Field(default_factory=AgentCapabilities)
    defaultInputModes: List[str] = Field(default=["text"], description="Supported input modes")
    defaultOutputModes: List[str] = Field(default=["text"], description="Supported output modes")


class AgentRegistry(BaseModel):
    """Agent Registry model with configuration and metadata - LiteLLM A2A Compatible"""
    # Core Identity
    agent_id: str = Field(..., description="Unique agent identifier")
    agent_name: str = Field(..., description="Display name of the agent")
    agent_type: AgentType = Field(..., description="Type of agent (hyperscalar, framework, or a2a)")
    provider: AgentProvider = Field(..., description="Provider name")
    
    # Agent Card (A2A Protocol)
    agent_card: Optional[Dict[str, Any]] = Field(None, description="A2A Agent Card with capabilities")
    
    # Connection Details
    api_base: Optional[str] = Field(None, description="Base URL for LiteLLM api_base")
    api_endpoint: Optional[str] = Field(None, description="Full API endpoint URL")
    api_version: Optional[str] = Field(None, description="API version")
    
    # Authentication
    auth_type: AuthType = Field(default=AuthType.API_KEY, description="Authentication type")
    api_key_required: bool = Field(default=True, description="Whether API key is required")
    
    # Model/Agent Configuration
    litellm_model_name: Optional[str] = Field(None, description="LiteLLM model format string")
    config_json: Dict[str, Any] = Field(default_factory=dict, description="Provider-specific configuration")
    
    # Capabilities & Skills
    skills: Optional[List[Dict[str, Any]]] = Field(None, description="Agent skills for A2A discovery")
    supported_input_modes: Optional[List[str]] = Field(None, description="Supported input modes")
    supported_output_modes: Optional[List[str]] = Field(None, description="Supported output modes")
    
    # Metadata
    description: Optional[str] = Field(None, description="Description of the agent")
    version: str = Field(default="1.0.0", description="Agent version")
    tags: Optional[List[str]] = Field(None, description="Tags for categorization")
    industry: Optional[List[str]] = Field(None, description="Industry verticals the agent specializes in")
    region: Optional[List[str]] = Field(None, description="Deployment regions the agent operates in")
    
    # Status & Lifecycle
    is_active: bool = Field(default=True, description="Whether the agent is active")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")

    class Config:
        from_attributes = True
        use_enum_values = True


class AgentRegistryCreate(BaseModel):
    """Model for creating a new agent in the registry"""
    # Core Identity
    agent_id: str = Field(..., description="Unique agent identifier")
    agent_name: str = Field(..., description="Display name of the agent")
    agent_type: AgentType = Field(..., description="Type of agent")
    provider: AgentProvider = Field(..., description="Provider name")
    
    # Agent Card (A2A Protocol)
    agent_card: Optional[Dict[str, Any]] = Field(None, description="A2A Agent Card")
    
    # Connection Details
    api_base: Optional[str] = Field(None, description="Base URL for LiteLLM")
    api_endpoint: Optional[str] = Field(None, description="Full API endpoint URL")
    api_version: Optional[str] = Field(None, description="API version")
    
    # Authentication
    auth_type: AuthType = Field(default=AuthType.API_KEY, description="Authentication type")
    api_key_required: bool = Field(default=True, description="Whether API key is required")
    
    # Model/Agent Configuration
    litellm_model_name: Optional[str] = Field(None, description="LiteLLM model format")
    config_json: Dict[str, Any] = Field(default_factory=dict, description="Provider-specific config")
    
    # Capabilities & Skills
    skills: Optional[List[Dict[str, Any]]] = Field(None, description="Agent skills")
    supported_input_modes: Optional[List[str]] = Field(default=["text"], description="Input modes")
    supported_output_modes: Optional[List[str]] = Field(default=["text"], description="Output modes")
    
    # Metadata
    description: Optional[str] = Field(None, description="Description of the agent")
    version: str = Field(default="1.0.0", description="Agent version")
    tags: Optional[List[str]] = Field(None, description="Tags for categorization")
    industry: Optional[List[str]] = Field(None, description="Industry verticals the agent specializes in")
    region: Optional[List[str]] = Field(None, description="Deployment regions the agent operates in")
    
    # Status
    is_active: bool = Field(default=True, description="Whether the agent is active")

    class Config:
        use_enum_values = True


class AgentRegistryUpdate(BaseModel):
    """Model for updating an existing agent in the registry"""
    # Core Identity (optional updates)
    agent_name: Optional[str] = Field(None, description="Display name of the agent")
    agent_type: Optional[AgentType] = Field(None, description="Type of agent")
    provider: Optional[AgentProvider] = Field(None, description="Provider name")
    
    # Agent Card (A2A Protocol)
    agent_card: Optional[Dict[str, Any]] = Field(None, description="A2A Agent Card")
    
    # Connection Details
    api_base: Optional[str] = Field(None, description="Base URL for LiteLLM")
    api_endpoint: Optional[str] = Field(None, description="Full API endpoint URL")
    api_version: Optional[str] = Field(None, description="API version")
    
    # Authentication
    auth_type: Optional[AuthType] = Field(None, description="Authentication type")
    api_key_required: Optional[bool] = Field(None, description="Whether API key is required")
    
    # Model/Agent Configuration
    litellm_model_name: Optional[str] = Field(None, description="LiteLLM model format")
    config_json: Optional[Dict[str, Any]] = Field(None, description="Provider-specific config")
    
    # Capabilities & Skills
    skills: Optional[List[Dict[str, Any]]] = Field(None, description="Agent skills")
    supported_input_modes: Optional[List[str]] = Field(None, description="Input modes")
    supported_output_modes: Optional[List[str]] = Field(None, description="Output modes")
    
    # Metadata
    description: Optional[str] = Field(None, description="Description of the agent")
    version: Optional[str] = Field(None, description="Agent version")
    tags: Optional[List[str]] = Field(None, description="Tags for categorization")
    industry: Optional[List[str]] = Field(None, description="Industry verticals the agent specializes in")
    region: Optional[List[str]] = Field(None, description="Deployment regions the agent operates in")
    
    # Status
    is_active: Optional[bool] = Field(None, description="Whether the agent is active")

    class Config:
        use_enum_values = True