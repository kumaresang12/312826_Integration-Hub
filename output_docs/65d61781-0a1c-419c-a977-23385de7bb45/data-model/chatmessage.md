# Entity — `ChatMessage`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:107` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ChatMessage` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ChatMessage plus 4 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ChatMessage {
    string role
    string content
    string name
    string tool_calls
    string tool_call_id
    string provider_specific_fields
  }
  ToolCall {
    string id
    string type
    string function
  }
  MCPProviderFields {
    string mcp_list_tools
    string mcp_tool_calls
    string mcp_call_results
  }
  ChatCompletionChoice {
    int index
    string message
    string finish_reason
  }
  ChatCompletionRequest {
    string model
    string messages
    string temperature
    string top_p
    string n
    string stream
    string stop
    string max_tokens
  }
  ChatMessage ||--o{ ToolCall : tool_calls
  ChatMessage }o--|| MCPProviderFields : provider_specific_fields
  ChatCompletionChoice }o--|| ChatMessage : message
  ChatCompletionRequest ||--o{ ChatMessage : messages
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `role` | `str` | yes | — | — | — |
| `content` | `str | list[dict[str, Any]] | None` | yes | — | — | — |
| `name` | `str | None` | yes | — | — | — |
| `tool_calls` | `list[ToolCall] | None` | yes | — | — | [ToolCall](toolcall.md) (1 → many) |
| `tool_call_id` | `str | None` | yes | — | — | — |
| `provider_specific_fields` | `MCPProviderFields | None` | yes | — | — | [MCPProviderFields](mcpproviderfields.md) (many → 1) |

## Outbound relations

- `tool_calls` → [ToolCall](toolcall.md) (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- `provider_specific_fields` → [MCPProviderFields](mcpproviderfields.md) (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

## Inbound relations

- [ChatCompletionChoice](chatcompletionchoice.md) via `message` (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- [ChatCompletionRequest](chatcompletionrequest.md) via `messages` (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
