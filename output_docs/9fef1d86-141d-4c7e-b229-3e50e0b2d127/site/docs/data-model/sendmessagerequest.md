# Entity — `SendMessageRequest`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:391` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SendMessageRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_SendMessageRequest plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  SendMessageRequest {
    string taskId
    string message
    string metadata
  }
  TaskMessage {
    string role
    string content
    date timestamp
    string metadata
  }
  SendMessageRequest }o--|| TaskMessage : message
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `taskId` | `Optional[str]` | yes | — | — | — |
| `message` | `TaskMessage` | yes | — | — | [TaskMessage](taskmessage.md) (many → 1) |
| `metadata` | `Dict[str, Any]` | yes | — | — | — |

## Outbound relations

- `message` → [TaskMessage](taskmessage.md) (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
