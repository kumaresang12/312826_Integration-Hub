# Entity — `ToolCall`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:75` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ToolCall` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ToolCall plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ToolCall {
    string id
    string type
    string function
  }
  ChatMessage {
    string role
    string content
    string name
    string tool_calls
    string tool_call_id
    string provider_specific_fields
  }
  MCPProviderFields {
    string mcp_list_tools
    string mcp_tool_calls
    string mcp_call_results
  }
  ChatMessage ||--o{ ToolCall : tool_calls
  MCPProviderFields ||--o{ ToolCall : mcp_tool_calls
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `type` | `str` | yes | — | — | — |
| `function` | `dict[str, Any]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ChatMessage](chatmessage.md) via `tool_calls` (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- [MCPProviderFields](mcpproviderfields.md) via `mcp_tool_calls` (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
