# Entity — `CancelTaskResponse`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:419` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::CancelTaskResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_CancelTaskResponse plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  CancelTaskResponse {
    boolean success
    string task
    string error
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
  CancelTaskResponse }o--|| A2ATask : task
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `success` | `bool` | no | — | — | — |
| `task` | `Optional[A2ATask]` | yes | — | — | [A2ATask](a2atask.md) (many → 1) |
| `error` | `Optional[str]` | yes | — | — | — |

## Outbound relations

- `task` → [A2ATask](a2atask.md) (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
