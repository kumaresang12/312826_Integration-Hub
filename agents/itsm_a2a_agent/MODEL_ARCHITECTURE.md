# Model Architecture - SDK vs Custom

This document explains which models use the A2A SDK and which are custom extensions for ITSM workflows.

## SDK-Based Models

### 1. Agent Card (`app/agent_card.py`)
**Uses SDK:** ✅ Full SDK
```python
from a2a import AgentCard, AgentSkill, AgentCapabilities, SupportedInterface
```
- `AgentCard` - Agent metadata
- `AgentSkill` - Skill definitions
- `AgentCapabilities` - Protocol capabilities (humanInTheLoop, etc.)
- `SupportedInterface` - Endpoint definitions

### 2. Task Models (`app/models/task.py`)
**Uses SDK:** ✅ Partial SDK + Extensions
```python
from a2a import Task, TaskState, TaskMessage, Artifact, ArtifactPart
```

**SDK Models Used:**
- `TaskState` - Task lifecycle states (submitted, working, etc.)
- `TaskMessage` - Base message format
- `Artifact` - Output artifacts
- `ArtifactPart` - Artifact parts (text, data)

**Custom Extensions:**
- `A2ATask` - Extended task with ITSM fields (incidentData, kbArticles, apiLogs)
- `StateTransition` - Custom state history tracking
- `APILogEntry` - ServiceNow API call logging
- `TaskArtifactPart` - Extended with `to_sdk_part()` conversion

**Why Extended?**
The base SDK `Task` model is extended to include ITSM-specific fields like incident data, KB articles, and API logs that aren't part of the standard A2A protocol.

### 3. Response Models (`app/models/responses.py`)
**Uses SDK:** ✅ Full SDK
```python
from a2a import TaskStatus, SendMessageResponse, Artifact
```

**SDK Models:**
- `TaskStatus` - Task status (aliased as `A2AStatus`)
- `SendMessageResponse` - Complete response structure
- `Artifact` - Response artifacts

**Custom Wrappers:**
- `A2AResponse` - Convenience wrapper with SDK conversion methods
- `A2AError` - JSON-RPC 2.0 error codes

**Why Wrapped?**
Provides backward compatibility and convenience methods while maintaining SDK compatibility.

## Custom Extension Models

### 4. HITL Models (`app/models/hitl.py`)
**Uses SDK:** ❌ Pure Custom (A2A Extension)
```python
# No SDK imports - this is a custom protocol extension
```

**Models:**
- `HITLStep` - Approval step types (summary, resolution, incident_not_found)
- `HITLDecision` - User decision (approved, rejected, request_changes)
- `HITLContext` - Full HITL workflow context

**Why Custom?**
HITL (Human-in-the-Loop) is a custom extension to the A2A protocol. While the agent declares `humanInTheLoop: true` in its capabilities (which IS part of the SDK's `AgentCapabilities`), the actual HITL workflow implementation is custom.

The A2A SDK provides the capability flag, but each agent implements HITL differently based on their needs. Our ITSM agent implements a dual-gate approval system with change requests.

### 5. ServiceNow Models (`app/models/servicenow.py`)
**Uses SDK:** ❌ Pure Custom (Domain-Specific)
```python
# No SDK imports - domain-specific models
```

**Models:**
- `Incident` - ServiceNow incident structure
- `KBArticle` - Knowledge base article
- `SimilarIncident` - Similar resolved incidents

**Why Custom?**
These are domain-specific data models for ServiceNow integration, not part of the A2A protocol.

## Message Flow with SDK

### Request Flow
```
Client → SDK Request Parsing → Custom Handler → SDK Response
```

**Example:**
```python
# 1. SDK parses incoming request
sdk_request = SendMessageRequest(**params)

# 2. Extract from SDK message
message_text = sdk_request.message.parts[0].text

# 3. Custom processing
task = await process_itsm_workflow(message_text)

# 4. Build SDK response
status = TaskStatus(state=task.state, message="...")
artifacts = [artifact.to_sdk_artifact() for artifact in task.artifacts]
response = SendMessageResponse(status=status, artifacts=artifacts)
```

### Response Flow
```
Custom Task → SDK Artifact Conversion → SDK Serialization → JSON-RPC
```

**Example:**
```python
# Custom artifact
custom_artifact = TaskArtifact(parts=[
    TaskArtifactPart(type="text", text="Result"),
    TaskArtifactPart(type="data", data={"incident": {...}})
])

# Convert to SDK
sdk_artifact = custom_artifact.to_sdk_artifact()

# Serialize with proper camelCase
response = sdk_artifact.model_dump(by_alias=True, exclude_none=True)
```

## Conversion Methods

### SDK → Custom
```python
def from_sdk_message(sdk_message: TaskMessage) -> TaskMessage:
    """Convert SDK message to custom format."""
    text = next((p.text for p in sdk_message.parts if p.kind == "text"), "")
    return TaskMessage(role=sdk_message.role, content=text)
```

### Custom → SDK
```python
def to_sdk_artifact(self) -> Artifact:
    """Convert custom artifact to SDK format."""
    return Artifact(parts=[part.to_sdk_part() for part in self.parts])

def to_sdk_part(self) -> ArtifactPart:
    """Convert custom part to SDK format."""
    if self.type == "text":
        return ArtifactPart(kind="text", text=self.text)
    return ArtifactPart(kind="data", data=self.data)
```

## Model Usage Guidelines

### When to Use SDK Models Directly
✅ Protocol-level operations (agent card, messages, artifacts)  
✅ JSON-RPC request/response handling  
✅ Standard task lifecycle management  
✅ Inter-agent communication  

### When to Use Custom Models
✅ Domain-specific data (ServiceNow incidents, KB articles)  
✅ Custom protocol extensions (HITL workflows)  
✅ Internal business logic  
✅ Logging and tracking (API calls, state transitions)  

### When to Extend SDK Models
✅ Need base SDK functionality + custom fields  
✅ Want SDK compatibility with additional metadata  
✅ Building on standard protocol with enhancements  

## Example: Task Model Architecture

```python
# SDK base (from a2a package)
class Task(BaseModel):
    task_id: str
    state: TaskState
    artifacts: List[Artifact]

# Our extension
class A2ATask(BaseModel):
    # SDK-compatible fields
    id: str  # Maps to task_id
    state: TaskState  # Uses SDK enum
    artifacts: List[TaskArtifact]  # Converts to SDK Artifact
    
    # ITSM-specific extensions
    incidentNumber: Optional[str] = None
    incidentData: Optional[Dict] = None
    kbArticles: List[Dict] = []
    hitlContext: Optional[HITLContext] = None
    apiLogs: List[APILogEntry] = []
    
    # Conversion method
    def to_sdk_task(self) -> Task:
        return Task(
            task_id=self.id,
            state=self.state,
            artifacts=[a.to_sdk_artifact() for a in self.artifacts]
        )
```

## Testing SDK Integration

### Verify SDK Models
```bash
# Check agent card uses SDK
curl http://localhost:8082/.well-known/agent.json | jq '.capabilities.humanInTheLoop'
# Should return: true (using SDK's AgentCapabilities)

# Check message uses SDK format
curl -X POST http://localhost:8082/a2a -d '{
  "jsonrpc": "2.0",
  "method": "message/send",
  "params": {
    "message": {
      "role": "user",
      "parts": [{"kind": "text", "text": "test"}]
    }
  }
}' | jq '.result.artifacts[0].parts'
# Should return SDK-formatted parts with "kind" field
```

### Verify Custom Extensions
```bash
# Check HITL context (custom)
curl http://localhost:8082/tasks/{taskId} | jq '.hitlContext'
# Should return custom HITL fields (step, prompt, iteration, etc.)

# Check ServiceNow data (custom)
curl http://localhost:8082/tasks/{taskId} | jq '.incidentData'
# Should return ServiceNow incident structure
```

## Summary

| Component | SDK Usage | Type | Notes |
|-----------|-----------|------|-------|
| Agent Card | ✅ Full | Protocol | AgentCard, AgentSkill, AgentCapabilities |
| Task Models | ✅ Partial | Hybrid | SDK base + ITSM extensions |
| Messages | ✅ Full | Protocol | TaskMessage, ArtifactPart |
| Artifacts | ✅ Full | Protocol | Artifact with conversion methods |
| Responses | ✅ Full | Protocol | TaskStatus, SendMessageResponse |
| HITL Models | ❌ Custom | Extension | Custom approval workflow |
| ServiceNow | ❌ Custom | Domain | ServiceNow-specific data |

**Key Principle:** Use SDK for protocol, extend for business logic.
