# Entity — `A2ATask`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:343` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2ATask` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_A2ATask plus 5 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  A2ATask {
    string id
    string agentId
    string state
    string stateHistory
    string messages
    string artifacts
    string metadata
    date createdAt
  }
  TaskMessage {
    string role
    string content
    date timestamp
    string metadata
  }
  TaskArtifact {
    string id
    string name
    string mimeType
    string data
    string metadata
  }
  CancelTaskResponse {
    boolean success
    string task
    string error
  }
  GetTaskResponse {
    string task
  }
  SendMessageResponse {
    string task
  }
  A2ATask ||--o{ TaskMessage : messages
  A2ATask ||--o{ TaskArtifact : artifacts
  CancelTaskResponse }o--|| A2ATask : task
  GetTaskResponse }o--|| A2ATask : task
  SendMessageResponse }o--|| A2ATask : task
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `agentId` | `str` | yes | — | — | — |
| `state` | `TaskState` | yes | — | — | — |
| `stateHistory` | `List[Dict[str, Any]]` | yes | — | — | — |
| `messages` | `List[TaskMessage]` | yes | — | — | [TaskMessage](taskmessage.md) (1 → many) |
| `artifacts` | `List[TaskArtifact]` | yes | — | — | [TaskArtifact](taskartifact.md) (1 → many) |
| `metadata` | `Dict[str, Any]` | yes | — | — | — |
| `createdAt` | `datetime` | yes | — | — | — |
| `updatedAt` | `datetime` | yes | — | — | — |
| `completedAt` | `Optional[datetime]` | yes | — | — | — |

## Outbound relations

- `messages` → [TaskMessage](taskmessage.md) (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- `artifacts` → [TaskArtifact](taskartifact.md) (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

## Inbound relations

- [CancelTaskResponse](canceltaskresponse.md) via `task` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- [GetTaskResponse](gettaskresponse.md) via `task` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- [SendMessageResponse](sendmessageresponse.md) via `task` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
