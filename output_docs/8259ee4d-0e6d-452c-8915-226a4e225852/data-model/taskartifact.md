# Entity — `TaskArtifact`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:326` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::TaskArtifact` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_TaskArtifact plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  TaskArtifact {
    string id
    string name
    string mimeType
    string data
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
  A2ATask ||--o{ TaskArtifact : artifacts
  DelegatedTask ||--o{ TaskArtifact : artifacts
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `name` | `Optional[str]` | yes | — | — | — |
| `mimeType` | `str` | yes | — | — | — |
| `data` | `Any` | yes | — | — | — |
| `metadata` | `Dict[str, Any]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2ATask](a2atask.md) via `artifacts` (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- [DelegatedTask](delegatedtask.md) via `artifacts` (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
