# Entity — `MCPProviderFields`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:93` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::MCPProviderFields` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_MCPProviderFields plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  MCPProviderFields {
    string mcp_list_tools
    string mcp_tool_calls
    string mcp_call_results
  }
  ToolCall {
    string id
    string type
    string function
  }
  MCPToolCallResult {
    string tool_call_id
    string result
    string name
  }
  ChatMessage {
    string role
    string content
    string name
    string tool_calls
    string tool_call_id
    string provider_specific_fields
  }
  MCPProviderFields ||--o{ ToolCall : mcp_tool_calls
  MCPProviderFields ||--o{ MCPToolCallResult : mcp_call_results
  ChatMessage }o--|| MCPProviderFields : provider_specific_fields
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `mcp_list_tools` | `list[dict[str, Any]] | None` | yes | — | — | — |
| `mcp_tool_calls` | `list[ToolCall] | None` | yes | — | — | [ToolCall](toolcall.md) (1 → many) |
| `mcp_call_results` | `list[MCPToolCallResult] | None` | yes | — | — | [MCPToolCallResult](mcptoolcallresult.md) (1 → many) |

## Outbound relations

- `mcp_tool_calls` → [ToolCall](toolcall.md) (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- `mcp_call_results` → [MCPToolCallResult](mcptoolcallresult.md) (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

## Inbound relations

- [ChatMessage](chatmessage.md) via `provider_specific_fields` (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
