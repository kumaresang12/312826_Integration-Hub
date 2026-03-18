"""
A2A (Agent-to-Agent) Protocol Models
Based on Google A2A Protocol Specification v1.0
Reference: https://google.github.io/A2A/

These models define the data structures for A2A-compliant agent discovery,
task delegation, and inter-agent communication.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, HttpUrl


# =============================================================================
# ENUMERATIONS
# =============================================================================


class ProtocolBinding(str, Enum):
    """Supported protocol bindings for agent communication"""
    JSONRPC = "jsonrpc"          # JSON-RPC 2.0 over HTTP/HTTPS
    GRPC = "grpc"                # gRPC
    HTTP_JSON = "http+json"      # Plain HTTP with JSON payloads


class TaskState(str, Enum):
    """A2A Task lifecycle states"""
    SUBMITTED = "submitted"       # Task received, not yet processing
    WORKING = "working"           # Task is being processed
    INPUT_REQUIRED = "input-required"  # Awaiting additional input
    COMPLETED = "completed"       # Task finished successfully
    FAILED = "failed"             # Task failed
    CANCELED = "canceled"         # Task was canceled


class SecuritySchemeType(str, Enum):
    """OpenAPI-style security scheme types"""
    API_KEY = "apiKey"
    HTTP = "http"                 # Bearer, Basic, etc.
    OAUTH2 = "oauth2"
    OPENID_CONNECT = "openIdConnect"
    MUTUAL_TLS = "mutualTLS"


class AuthLocation(str, Enum):
    """Where to pass the API key"""
    HEADER = "header"
    QUERY = "query"
    COOKIE = "cookie"


# =============================================================================
# SECURITY MODELS
# =============================================================================


class SecurityScheme(BaseModel):
    """OpenAPI-style security scheme definition for A2A agents"""
    type: SecuritySchemeType = Field(..., description="Type of security scheme")
    description: Optional[str] = Field(None, description="Security scheme description")
    
    # For apiKey
    name: Optional[str] = Field(None, description="Name of the header, query, or cookie parameter")
    in_: Optional[AuthLocation] = Field(None, alias="in", description="Location of the API key")
    
    # For http
    scheme: Optional[str] = Field(None, description="HTTP auth scheme (bearer, basic)")
    bearer_format: Optional[str] = Field(None, alias="bearerFormat", description="Bearer token format hint")
    
    # For oauth2
    flows: Optional[Dict[str, Any]] = Field(None, description="OAuth2 flows configuration")
    
    # For openIdConnect
    openid_connect_url: Optional[str] = Field(None, alias="openIdConnectUrl", description="OpenID Connect discovery URL")

    class Config:
        populate_by_name = True


# =============================================================================
# AGENT PROVIDER
# =============================================================================


class A2AAgentProvider(BaseModel):
    """Organization/provider information for an A2A agent"""
    organization: str = Field(..., description="Organization name")
    url: Optional[str] = Field(None, description="Organization URL")


# =============================================================================
# AGENT SKILLS
# =============================================================================


class A2AAgentSkill(BaseModel):
    """
    A2A Agent Skill definition with full specification.
    Skills represent discrete capabilities an agent can perform.
    """
    id: str = Field(..., description="Unique skill identifier")
    name: str = Field(..., description="Human-readable skill name")
    description: Optional[str] = Field(None, description="Detailed skill description")
    tags: List[str] = Field(default_factory=list, description="Tags for skill categorization")
    examples: List[str] = Field(
        default_factory=list,
        description="Example prompts/inputs that demonstrate this skill"
    )
    inputModes: List[str] = Field(
        default=["text/plain"],
        description="Supported input MIME types (e.g., 'text/plain', 'application/json', 'image/png')"
    )
    outputModes: List[str] = Field(
        default=["text/plain"],
        description="Supported output MIME types"
    )

    def matches_input_mode(self, mode: str) -> bool:
        """Check if this skill supports the given input mode"""
        return mode in self.inputModes or any(
            m.startswith(mode.split('/')[0] + '/') for m in self.inputModes
        )

    def matches_output_mode(self, mode: str) -> bool:
        """Check if this skill supports the given output mode"""
        return mode in self.outputModes or any(
            m.startswith(mode.split('/')[0] + '/') for m in self.outputModes
        )


# =============================================================================
# AGENT CAPABILITIES
# =============================================================================


class A2AAgentCapabilities(BaseModel):
    """
    A2A Agent Capabilities specification.
    Defines protocol-level features the agent supports.
    """
    streaming: bool = Field(
        default=False,
        description="Whether the agent supports streaming responses"
    )
    pushNotifications: bool = Field(
        default=False,
        description="Whether the agent supports push notifications for task updates"
    )
    stateTransitionHistory: bool = Field(
        default=False,
        description="Whether the agent maintains task state transition history"
    )
    extendedAgentCard: bool = Field(
        default=False,
        description="Whether an extended agent card is available at /extendedAgentCard"
    )
    extensions: List[str] = Field(
        default_factory=list,
        description="List of supported A2A extensions"
    )


# =============================================================================
# SUPPORTED INTERFACES
# =============================================================================


class SupportedInterface(BaseModel):
    """
    A2A Supported Interface - defines a protocol endpoint.
    Agents can expose multiple interfaces (HTTP, gRPC, etc.)
    """
    url: str = Field(..., description="Base URL for this interface")
    protocolBinding: ProtocolBinding = Field(
        default=ProtocolBinding.HTTP_JSON,
        description="Protocol binding type"
    )
    protocolVersion: str = Field(
        default="1.0",
        description="A2A protocol version supported by this interface"
    )


# =============================================================================
# AGENT CARD SIGNATURE
# =============================================================================


class AgentCardSignature(BaseModel):
    """JWS signature for agent card verification"""
    algorithm: str = Field(..., description="JWS algorithm (e.g., RS256)")
    keyId: str = Field(..., description="Key identifier")
    signature: str = Field(..., description="JWS signature value")


# =============================================================================
# A2A AGENT CARD (FULL SPECIFICATION)
# =============================================================================


class A2AAgentCard(BaseModel):
    """
    Full A2A Protocol Agent Card (v1.0 compliant).
    
    The Agent Card is a JSON metadata document that serves as a "digital business card"
    for AI agents, containing all information needed for discovery and interaction.
    
    This is discoverable at: /.well-known/agent.json
    """
    # Core Identity (REQUIRED)
    name: str = Field(..., description="Human-readable agent name")
    description: str = Field(..., description="Agent description")
    
    # Unique Instance Identifier
    agentId: Optional[str] = Field(
        None,
        description="Unique identifier for this agent instance"
    )
    
    # Version
    version: str = Field(default="1.0.0", description="Agent version")
    
    # Interfaces (replaces single 'url' field)
    supportedInterfaces: List[SupportedInterface] = Field(
        default_factory=list,
        description="List of supported protocol interfaces"
    )
    
    # Legacy URL field (for backward compatibility)
    url: Optional[str] = Field(
        None,
        description="Primary agent URL (deprecated, use supportedInterfaces)"
    )
    
    # Provider Information
    provider: Optional[A2AAgentProvider] = Field(
        None,
        description="Organization/provider information"
    )
    
    # Capabilities
    capabilities: A2AAgentCapabilities = Field(
        default_factory=A2AAgentCapabilities,
        description="Agent capabilities"
    )
    
    # Skills
    skills: List[A2AAgentSkill] = Field(
        default_factory=list,
        description="List of agent skills/capabilities"
    )
    
    # Security
    securitySchemes: Dict[str, SecurityScheme] = Field(
        default_factory=dict,
        description="Available security schemes (OpenAPI format)"
    )
    security: List[Dict[str, List[str]]] = Field(
        default_factory=list,
        description="Required security scheme(s) for accessing this agent"
    )
    
    # Input/Output Modes (agent-level defaults)
    defaultInputModes: List[str] = Field(
        default=["text/plain"],
        description="Default supported input MIME types"
    )
    defaultOutputModes: List[str] = Field(
        default=["text/plain"],
        description="Default supported output MIME types"
    )
    
    # Additional Metadata
    iconUrl: Optional[str] = Field(None, description="Agent icon URL")
    documentationUrl: Optional[str] = Field(None, description="Documentation URL")
    
    # Signatures (for verification)
    signatures: List[AgentCardSignature] = Field(
        default_factory=list,
        description="JWS signatures for agent card verification"
    )
    
    # Timestamps
    createdAt: Optional[datetime] = Field(None, description="When the agent card was created")
    updatedAt: Optional[datetime] = Field(None, description="When the agent card was last updated")

    class Config:
        populate_by_name = True

    def get_primary_url(self) -> Optional[str]:
        """Get the primary interface URL"""
        if self.supportedInterfaces:
            return self.supportedInterfaces[0].url
        return self.url

    def supports_streaming(self) -> bool:
        """Check if agent supports streaming"""
        return self.capabilities.streaming

    def has_skill(self, skill_id: str) -> bool:
        """Check if agent has a specific skill"""
        return any(s.id == skill_id for s in self.skills)

    def find_skills_by_tag(self, tag: str) -> List[A2AAgentSkill]:
        """Find skills by tag"""
        return [s for s in self.skills if tag in s.tags]

    def matches_input_modes(self, required_modes: List[str]) -> bool:
        """Check if agent supports all required input modes"""
        for mode in required_modes:
            if mode not in self.defaultInputModes:
                # Check skill-level modes
                if not any(s.matches_input_mode(mode) for s in self.skills):
                    return False
        return True


# =============================================================================
# A2A TASK MODELS
# =============================================================================


class TaskArtifact(BaseModel):
    """Output artifact produced by a task"""
    id: str = Field(..., description="Unique artifact identifier")
    name: Optional[str] = Field(None, description="Artifact name")
    mimeType: str = Field(default="text/plain", description="MIME type of the artifact")
    data: Any = Field(..., description="Artifact data (inline or reference)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class TaskMessage(BaseModel):
    """Message in a task conversation"""
    role: str = Field(..., description="Message role (user, agent)")
    content: Any = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class A2ATask(BaseModel):
    """
    A2A Task - represents a unit of work delegated to an agent.
    Tasks are created when a client sends a message to an agent.
    """
    id: str = Field(..., description="Unique task identifier")
    agentId: str = Field(..., description="Target agent identifier")
    
    # State
    state: TaskState = Field(default=TaskState.SUBMITTED, description="Current task state")
    stateHistory: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="History of state transitions"
    )
    
    # Conversation
    messages: List[TaskMessage] = Field(default_factory=list, description="Task conversation")
    
    # Outputs
    artifacts: List[TaskArtifact] = Field(default_factory=list, description="Task outputs")
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Task metadata")
    
    # Timestamps
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)
    completedAt: Optional[datetime] = Field(None)

    def add_state_transition(self, new_state: TaskState, reason: Optional[str] = None):
        """Record a state transition"""
        self.stateHistory.append({
            "from": self.state.value,
            "to": new_state.value,
            "timestamp": datetime.utcnow().isoformat(),
            "reason": reason
        })
        self.state = new_state
        self.updatedAt = datetime.utcnow()
        if new_state in (TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELED):
            self.completedAt = datetime.utcnow()


# =============================================================================
# A2A REQUEST/RESPONSE MODELS
# =============================================================================


class SendMessageRequest(BaseModel):
    """Request to send a message to an agent (initiates or continues a task)"""
    taskId: Optional[str] = Field(None, description="Existing task ID (for continuation)")
    message: TaskMessage = Field(..., description="Message to send")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SendMessageResponse(BaseModel):
    """Response from sending a message"""
    task: A2ATask = Field(..., description="Updated task object")


class GetTaskRequest(BaseModel):
    """Request to get task status"""
    taskId: str = Field(..., description="Task ID to query")


class GetTaskResponse(BaseModel):
    """Response with task status"""
    task: A2ATask = Field(..., description="Current task state")


class CancelTaskRequest(BaseModel):
    """Request to cancel a task"""
    taskId: str = Field(..., description="Task ID to cancel")
    reason: Optional[str] = Field(None, description="Cancellation reason")


class CancelTaskResponse(BaseModel):
    """Response from task cancellation"""
    success: bool
    task: Optional[A2ATask] = None
    error: Optional[str] = None


# =============================================================================
# DISCOVERY MODELS
# =============================================================================


class AgentDiscoveryQuery(BaseModel):
    """Query parameters for agent discovery"""
    skill: Optional[str] = Field(None, description="Filter by skill ID or name")
    tags: List[str] = Field(default_factory=list, description="Filter by tags")
    inputModes: List[str] = Field(default_factory=list, description="Required input modes")
    outputModes: List[str] = Field(default_factory=list, description="Required output modes")
    capabilities: Dict[str, bool] = Field(
        default_factory=dict,
        description="Required capabilities (e.g., {'streaming': True})"
    )
    provider: Optional[str] = Field(None, description="Filter by provider organization")


class AgentDiscoveryResult(BaseModel):
    """Result from agent discovery"""
    agents: List[A2AAgentCard] = Field(default_factory=list)
    total: int = Field(default=0)
    query: Optional[AgentDiscoveryQuery] = None


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================


def convert_legacy_skill_to_a2a(legacy_skill: Dict[str, Any]) -> A2AAgentSkill:
    """
    Convert a legacy skill dict to A2A-compliant AgentSkill.
    Used for migrating existing agent_registry entries.
    """
    return A2AAgentSkill(
        id=legacy_skill.get("id", ""),
        name=legacy_skill.get("name", ""),
        description=legacy_skill.get("description"),
        tags=legacy_skill.get("tags", []),
        examples=legacy_skill.get("examples", []),
        inputModes=legacy_skill.get("inputModes", ["text/plain"]),
        outputModes=legacy_skill.get("outputModes", ["text/plain"])
    )


def convert_legacy_agent_card_to_a2a(
    agent_id: str,
    legacy_card: Dict[str, Any],
    skills: Optional[List[Dict[str, Any]]] = None,
    provider_name: Optional[str] = None
) -> A2AAgentCard:
    """
    Convert a legacy agent_card JSONB to full A2A Agent Card.
    """
    # Convert legacy capabilities
    legacy_caps = legacy_card.get("capabilities", {})
    capabilities = A2AAgentCapabilities(
        streaming=legacy_caps.get("streaming", False),
        pushNotifications=legacy_caps.get("pushNotifications", False),
        stateTransitionHistory=legacy_caps.get("stateTransitionHistory", False)
    )
    
    # Build supported interfaces from legacy URL
    interfaces = []
    if legacy_card.get("url"):
        interfaces.append(SupportedInterface(
            url=legacy_card["url"],
            protocolBinding=ProtocolBinding.HTTP_JSON,
            protocolVersion="1.0"
        ))
    
    # Convert skills
    a2a_skills = []
    if skills:
        for skill in skills:
            a2a_skills.append(convert_legacy_skill_to_a2a(skill))
    
    # Build provider
    provider = None
    if provider_name:
        provider = A2AAgentProvider(organization=provider_name)
    
    return A2AAgentCard(
        agentId=agent_id,
        name=legacy_card.get("name", ""),
        description=legacy_card.get("description", ""),
        version=legacy_card.get("version", "1.0.0"),
        supportedInterfaces=interfaces,
        url=legacy_card.get("url"),
        provider=provider,
        capabilities=capabilities,
        skills=a2a_skills,
        defaultInputModes=legacy_card.get("defaultInputModes", ["text/plain"]),
        defaultOutputModes=legacy_card.get("defaultOutputModes", ["text/plain"]),
        documentationUrl=legacy_card.get("documentationUrl")
    )
