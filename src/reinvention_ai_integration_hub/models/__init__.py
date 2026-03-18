"""
Models package

Includes:
- Tenant configuration models
- Chat completion models
- Agent registry models
- A2A Protocol models (v1.0 compliant)
"""

from models.tenant_config import TenantConfig
from models.chat_completion import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    ChatCompletionChoice,
    ChatCompletionUsage,
    DocumentReference
)
from models.agent_registry import (
    AgentRegistry,
    AgentRegistryCreate,
    AgentRegistryUpdate,
    AgentType,
    AgentProvider,
    AuthType,
    AgentSkill,
    AgentCapabilities,
    AgentCard,
)
from models.a2a_protocol import (
    # A2A Core Models
    A2AAgentCard,
    A2AAgentSkill,
    A2AAgentCapabilities,
    A2AAgentProvider,
    SupportedInterface,
    SecurityScheme,
    ProtocolBinding,
    # A2A Task Models
    A2ATask,
    TaskState,
    TaskMessage,
    TaskArtifact,
    # A2A Request/Response
    SendMessageRequest,
    SendMessageResponse,
    GetTaskRequest,
    GetTaskResponse,
    # A2A Discovery
    AgentDiscoveryQuery,
    AgentDiscoveryResult,
    # Utilities
    convert_legacy_agent_card_to_a2a,
    convert_legacy_skill_to_a2a,
)

__all__ = [
    # Tenant Config
    "TenantConfig",
    
    # Chat Completion
    "ChatCompletionRequest",
    "ChatCompletionResponse",
    "ChatMessage",
    "ChatCompletionChoice",
    "ChatCompletionUsage",
    "DocumentReference"
    
    # Agent Registry
    "AgentRegistry",
    "AgentRegistryCreate",
    "AgentRegistryUpdate",
    "AgentType",
    "AgentProvider",
    "AuthType",
    "AgentSkill",
    "AgentCapabilities",
    "AgentCard",
    
    # A2A Protocol
    "A2AAgentCard",
    "A2AAgentSkill",
    "A2AAgentCapabilities",
    "A2AAgentProvider",
    "SupportedInterface",
    "SecurityScheme",
    "ProtocolBinding",
    "A2ATask",
    "TaskState",
    "TaskMessage",
    "TaskArtifact",
    "SendMessageRequest",
    "SendMessageResponse",
    "GetTaskRequest",
    "GetTaskResponse",
    "AgentDiscoveryQuery",
    "AgentDiscoveryResult",
    "convert_legacy_agent_card_to_a2a",
    "convert_legacy_skill_to_a2a",
]
