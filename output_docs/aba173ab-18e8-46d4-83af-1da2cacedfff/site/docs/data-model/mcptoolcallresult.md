# Entity — `MCPToolCallResult`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:83` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::MCPToolCallResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_MCPToolCallResult plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  MCPToolCallResult {
    string tool_call_id
    string result
    string name
  }
  MCPProviderFields {
    string mcp_list_tools
    string mcp_tool_calls
    string mcp_call_results
  }
  MCPProviderFields ||--o{ MCPToolCallResult : mcp_call_results
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tool_call_id` | `str` | yes | — | — | — |
| `result` | `Any` | yes | — | — | — |
| `name` | `str | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [MCPProviderFields](mcpproviderfields.md) via `mcp_call_results` (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
