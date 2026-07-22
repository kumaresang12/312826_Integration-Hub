# Entity — `TaskMessage`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:335` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::TaskMessage` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_TaskMessage plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  TaskMessage {
    string role
    string content
    date timestamp
    string metadata
  }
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
  DelegatedTask {
    string task_id
    string agent_id
    string agent_card
    string requirements
    string state
    string state_history
    string messages
    string artifacts
  }
  SendMessageRequest {
    string taskId
    string message
    string metadata
  }
  A2ATask ||--o{ TaskMessage : messages
  DelegatedTask ||--o{ TaskMessage : messages
  SendMessageRequest }o--|| TaskMessage : message
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `role` | `str` | yes | — | — | — |
| `content` | `Any` | yes | — | — | — |
| `timestamp` | `datetime` | yes | — | — | — |
| `metadata` | `Dict[str, Any]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2ATask](a2atask.md) via `messages` (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- [DelegatedTask](delegatedtask.md) via `messages` (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- [SendMessageRequest](sendmessagerequest.md) via `message` (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
