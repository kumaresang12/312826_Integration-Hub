# Entity — `AgenticMetadata`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:40` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::AgenticMetadata` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_AgenticMetadata plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ToolOption {
    string tool_call_id
    string tool_name
    string description
    string arguments
    string confidence
    boolean requires_approval
  }
  ChatCompletionResponse {
    string id
    string object
    int created
    string model
    string choices
    string usage
    string agentic_metadata
  }
  AgenticMetadata ||--o{ ToolOption : pending_tool_calls
  ChatCompletionResponse }o--|| AgenticMetadata : agentic_metadata
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `state` | `AgenticState` | yes | — | — | — |
| `conversation_id` | `str | None` | yes | — | — | — |
| `turn_count` | `int` | yes | — | — | — |
| `message` | `str | None` | yes | — | — | — |
| `pending_tool_calls` | `list[ToolOption] | None` | yes | — | — | [ToolOption](tooloption.md) (1 → many) |
| `selected_tool_call_id` | `str | None` | yes | — | — | — |
| `execution_payload` | `dict[str, Any] | None` | yes | — | — | — |
| `tool_activity` | `list[dict[str, Any]] | None` | yes | — | — | — |
| `workflow_id` | `str | None` | yes | — | — | — |

## Outbound relations

- `pending_tool_calls` → [ToolOption](tooloption.md) (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

## Inbound relations

- [ChatCompletionResponse](chatcompletionresponse.md) via `agentic_metadata` (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
