# A2A SDK Integration Guide

This document explains how the ITSM A2A Agent uses the official [a2a-python SDK](https://github.com/a2aproject/a2a-python).

## Why Use the A2A SDK?

The official A2A Python SDK provides:
- ✅ **Validated Protocol Compliance** - Ensures proper A2A v1.0 implementation
- ✅ **Type Safety** - Pydantic models with proper validation
- ✅ **Future-Proof** - Automatic updates with protocol evolution
- ✅ **Reduced Boilerplate** - Pre-built models and serialization
- ✅ **Community Standard** - Interoperability with other A2A agents

## SDK Components Used

### 1. Agent Card (`app/agent_card.py`)

**Before (Manual):**
```python
AGENT_CARD = {
    "name": "ITSM Agent",
    "agentId": "itsm-001",
    # ... manual dict construction
}
```

**After (SDK):**
```python
from a2a import AgentCard, AgentSkill, AgentCapabilities

def build_agent_card() -> AgentCard:
    return AgentCard(
        name=settings.agent_name,
        agent_id=settings.agent_id,
        capabilities=AgentCapabilities(
            human_in_the_loop=True,
            state_transition_history=True,
        ),
        skills=[
            AgentSkill(
                skill_id="incident-retrieval",
                name="Incident Retrieval",
                description="...",
            )
        ]
    )
```

**Benefits:**
- Type validation via Pydantic
- Proper camelCase/snake_case serialization
- Automatic schema compliance

### 2. Message Handling (`app/main.py`)

**Before (Manual):**
```python
def handle_message(params: dict):
    message = params.get("message", {})
    parts = message.get("parts", [])
    # Manual parsing...
```

**After (SDK):**
```python
from a2a import SendMessageRequest, TaskMessage

async def handle_message_send_sdk(sdk_request: SendMessageRequest):
    message = sdk_request.message
    task_id = sdk_request.task_id
    
    # Extract text from SDK message
    for part in message.parts:
        if part.kind == "text":
            text = part.text
```

**Benefits:**
- Automatic request validation
- Type-safe message extraction
- Proper JSON-RPC 2.0 compliance

### 3. Task Models (`app/models/task.py`)

**SDK Integration:**
```python
from a2a import Task, TaskState, Artifact, ArtifactPart

class TaskArtifact(BaseModel):
    parts: List[TaskArtifactPart]
    
    def to_sdk_artifact(self) -> Artifact:
        """Convert to SDK artifact format."""
        return Artifact(parts=[
            part.to_sdk_part() for part in self.parts
        ])
```

**Benefits:**
- Seamless conversion to SDK models
- Maintains custom extensions while SDK-compatible
- Future-proof for SDK updates

### 4. Response Building (`app/main.py`)

**Before (Manual):**
```python
def build_response(task):
    return {
        "state": task.state,
        "artifacts": [...],  # Manual construction
    }
```

**After (SDK):**
```python
from a2a import TaskStatus, Artifact

def build_a2a_result_sdk(task):
    # Convert artifacts to SDK format
    sdk_artifacts = [
        artifact.to_sdk_artifact() 
        for artifact in task.artifacts
    ]
    
    # Build status using SDK
    status = TaskStatus(
        state=task.state.value,
        message=get_status_message(task),
    )
    
    return {
        "state": task.state.value,
        "taskId": task.id,
        "artifacts": [a.model_dump(by_alias=True) for a in sdk_artifacts],
        "status": status.model_dump(by_alias=True),
    }
```

**Benefits:**
- Proper field naming (camelCase)
- Automatic validation
- SDK-compatible serialization

## Installation

The SDK is included in `requirements.txt`:

```txt
# A2A SDK
a2a-python>=0.1.0
```

Install with:
```bash
pip install -r requirements.txt
```

## Key SDK Models Reference

### AgentCard
```python
from a2a import AgentCard, AgentSkill, AgentCapabilities

card = AgentCard(
    name="My Agent",
    agent_id="agent-001",
    version="1.0.0",
    capabilities=AgentCapabilities(
        human_in_the_loop=True,
        streaming=False,
    ),
    skills=[AgentSkill(...)]
)
```

### Messages
```python
from a2a import TaskMessage, ArtifactPart

message = TaskMessage(
    role="user",
    parts=[
        ArtifactPart(kind="text", text="Hello"),
        ArtifactPart(kind="data", data={"key": "value"})
    ]
)
```

### Tasks
```python
from a2a import Task, TaskState, TaskStatus

task = Task(
    task_id="task-001",
    state=TaskState.WORKING,
    status=TaskStatus(
        state="working",
        message="Processing..."
    )
)
```

### Artifacts
```python
from a2a import Artifact, ArtifactPart

artifact = Artifact(
    parts=[
        ArtifactPart(kind="text", text="Result"),
        ArtifactPart(kind="data", data={"result": "success"})
    ]
)
```

## Custom Extensions

The agent extends SDK models with custom fields for ITSM-specific needs:

### Extended Task Model
```python
from a2a import Task as A2ATaskBase

class A2ATask(BaseModel):
    # SDK-compatible fields
    id: str
    state: TaskState
    
    # Custom ITSM extensions
    incidentNumber: Optional[str] = None
    incidentData: Optional[Dict[str, Any]] = None
    kbArticles: List[Dict[str, Any]] = []
    hitlContext: Optional[Dict[str, Any]] = None
    apiLogs: List[APILogEntry] = []
```

### Conversion Methods
```python
def to_sdk_artifact(self) -> Artifact:
    """Convert custom artifact to SDK format."""
    return Artifact(parts=[part.to_sdk_part() for part in self.parts])
```

This approach maintains:
- ✅ SDK compatibility for protocol compliance
- ✅ Custom business logic for ITSM workflows
- ✅ Easy migration when SDK adds new features

## Protocol Compliance

The SDK ensures compliance with A2A v1.0:

1. **Agent Discovery** - `/.well-known/agent.json` using `AgentCard`
2. **JSON-RPC 2.0** - Proper request/response format
3. **Message Protocol** - `SendMessageRequest`/`SendMessageResponse`
4. **Task Lifecycle** - `TaskState` transitions
5. **Error Handling** - Standard error codes

## Testing SDK Integration

Verify SDK compliance:

```bash
# 1. Check agent card format
curl http://localhost:8082/.well-known/agent.json | jq

# Expected: Proper camelCase fields (agentId, supportedInterfaces, etc.)

# 2. Send SDK-formatted message
curl -X POST http://localhost:8082/a2a \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "test-001",
    "method": "message/send",
    "params": {
      "message": {
        "role": "user",
        "parts": [{"kind": "text", "text": "Test message"}]
      }
    }
  }' | jq

# Expected: Valid SDK-formatted response
```

## Migration Notes

### From Manual to SDK

**Step 1: Update Requirements**
```bash
# Add to requirements.txt
a2a-python>=0.1.0
```

**Step 2: Update Agent Card**
```python
# Replace dict with SDK model
from a2a import AgentCard
AGENT_CARD = build_agent_card().model_dump(by_alias=True)
```

**Step 3: Update Message Handling**
```python
# Use SDK request model
from a2a import SendMessageRequest
sdk_request = SendMessageRequest(**params)
```

**Step 4: Update Response Building**
```python
# Use SDK models for serialization
status.model_dump(by_alias=True, exclude_none=True)
```

## Best Practices

1. **Always use `by_alias=True`** when serializing SDK models to ensure proper camelCase
2. **Use `exclude_none=True`** to avoid sending null fields
3. **Extend, don't replace** - Keep SDK models as base, add custom fields
4. **Version pin** - Use `a2a-python>=0.1.0` for stability
5. **Type hints** - Use SDK types for parameters and returns

## Resources

- **A2A Python SDK**: https://github.com/a2aproject/a2a-python
- **A2A Protocol Spec**: https://a2aproject.org/protocol/
- **Agent Examples**: See SDK repository for reference implementations

## Troubleshooting

### Import Errors
```bash
# Ensure SDK is installed
pip install a2a-python

# Verify installation
python -c "import a2a; print(a2a.__version__)"
```

### Serialization Issues
```python
# Always use by_alias=True for SDK models
agent_card.model_dump(by_alias=True, exclude_none=True)
```

### Type Validation Errors
```python
# SDK enforces strict typing - ensure proper types
SendMessageRequest(
    message=TaskMessage(...),  # Must be TaskMessage, not dict
    task_id="string-value"      # Must be string, not int
)
```

## Future SDK Features

The SDK will evolve with new A2A protocol features:
- **Streaming Support** - Real-time message streaming
- **Push Notifications** - Proactive agent updates
- **Extended Capabilities** - New protocol extensions

By using the SDK, this agent automatically benefits from future enhancements.
