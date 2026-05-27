"""Task models for A2A protocol implementation using SDK."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

# Import A2A SDK models
from a2a.types import (
    Task as A2ATaskBase,
    TaskState as A2ATaskState,
    Message as A2AMessage,
    Artifact,
    Part,
    Role,
)


class TaskState(str, Enum):
    """A2A Task lifecycle states (SDK compatible)."""
    
    SUBMITTED = "submitted"
    WORKING = "working"
    INPUT_REQUIRED = "input-required"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StateTransition(BaseModel):
    """Records a state transition in task history."""
    
    fromState: Optional[str] = None
    toState: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    reason: Optional[str] = None
    triggeredBy: str = "system"  # "user" | "system" | email


class APILogEntry(BaseModel):
    """ServiceNow API call log entry."""
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    method: str  # GET, POST, PUT, DELETE
    endpoint: str  # /api/now/table/incident
    statusCode: int
    durationMs: float
    error: Optional[str] = None


class TaskMessage(BaseModel):
    """A2A protocol message (extends SDK model)."""
    
    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    def to_sdk_message(self) -> A2AMessage:
        """Convert to SDK message format."""
        # Convert string role to SDK enum
        if self.role.lower() == "user":
            sdk_role = Role.ROLE_USER
        elif self.role.lower() in ("assistant", "agent"):
            sdk_role = Role.ROLE_AGENT
        else:
            sdk_role = Role.ROLE_USER  # default
        
        return A2AMessage(
            role=sdk_role,
            parts=[Part(text=self.content)]
        )


class TaskArtifactPart(BaseModel):
    """Part of a task artifact (SDK compatible)."""
    
    type: str  # "text" | "data"
    text: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    
    def to_sdk_part(self) -> Part:
        """Convert to SDK artifact part."""
        if self.type == "text" and self.text:
            return Part(text=self.text)
        elif self.type == "data" and self.data:
            # SDK Part doesn't support data directly, convert to text
            return Part(text=str(self.data))
        return Part(text="")


class TaskArtifact(BaseModel):
    """Task output artifact (SDK compatible)."""
    
    parts: List[TaskArtifactPart] = Field(default_factory=list)
    
    def to_sdk_artifact(self) -> Artifact:
        """Convert to SDK artifact."""
        return Artifact(parts=[part.to_sdk_part() for part in self.parts])


class A2ATask(BaseModel):
    """Complete A2A task with state management."""
    
    id: str
    agentId: str = "itsm-a2a-001"
    state: TaskState = TaskState.SUBMITTED
    stateHistory: List[StateTransition] = Field(default_factory=list)
    messages: List[TaskMessage] = Field(default_factory=list)
    artifacts: List[TaskArtifact] = Field(default_factory=list)
    hitlContext: Optional[Dict[str, Any]] = None
    apiLogs: List[APILogEntry] = Field(default_factory=list)
    incidentNumber: Optional[str] = None
    incidentData: Optional[Dict[str, Any]] = None
    kbArticles: List[Dict[str, Any]] = Field(default_factory=list)
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)
    
    def add_state_transition(
        self, 
        new_state: TaskState, 
        reason: Optional[str] = None,
        triggered_by: str = "system"
    ):
        """Add a state transition to history."""
        transition = StateTransition(
            fromState=self.state if self.state else None,
            toState=new_state,
            reason=reason,
            triggeredBy=triggered_by,
        )
        self.stateHistory.append(transition)
        self.state = new_state
        self.updatedAt = datetime.utcnow()
    
    def add_api_log(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration_ms: float,
        error: Optional[str] = None,
    ):
        """Add API call log entry (ring buffer, max 100)."""
        log = APILogEntry(
            method=method,
            endpoint=endpoint,
            statusCode=status_code,
            durationMs=duration_ms,
            error=error,
        )
        self.apiLogs.append(log)
        
        # Keep only last 100 entries
        if len(self.apiLogs) > 100:
            self.apiLogs = self.apiLogs[-100:]
        
        self.updatedAt = datetime.utcnow()
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """Add a message to the conversation."""
        message = TaskMessage(
            role=role,
            content=content,
            metadata=metadata or {},
        )
        self.messages.append(message)
        self.updatedAt = datetime.utcnow()
    
    def add_artifact(self, text: Optional[str] = None, data: Optional[Dict[str, Any]] = None):
        """Add an artifact to the task output."""
        parts = []
        if text:
            parts.append(TaskArtifactPart(type="text", text=text))
        if data:
            parts.append(TaskArtifactPart(type="data", data=data))
        
        if parts:
            artifact = TaskArtifact(parts=parts)
            self.artifacts.append(artifact)
            self.updatedAt = datetime.utcnow()
    
    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }
