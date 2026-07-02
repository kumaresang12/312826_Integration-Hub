# Entity — `ToolOption`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:25` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ToolOption` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ToolOption plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ToolOption {
    string tool_call_id
    string tool_name
    string description
    string arguments
    string confidence
    boolean requires_approval
  }
  AgenticMetadata {
    string state
    string conversation_id
    int turn_count
    string message
    string pending_tool_calls
    string selected_tool_call_id
    string execution_payload
    string tool_activity
  }
  AgenticMetadata ||--o{ ToolOption : pending_tool_calls
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tool_call_id` | `str` | yes | — | — | — |
| `tool_name` | `str` | yes | — | — | — |
| `description` | `str` | yes | — | — | — |
| `arguments` | `dict[str, Any]` | yes | — | — | — |
| `confidence` | `float | None` | yes | — | — | — |
| `requires_approval` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [AgenticMetadata](agenticmetadata.md) via `pending_tool_calls` (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
