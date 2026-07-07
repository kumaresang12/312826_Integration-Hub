# Entity — `ChatCompletionChoice`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:329` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ChatCompletionChoice` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ChatCompletionChoice plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ChatCompletionChoice {
    int index
    string message
    string finish_reason
  }
  ChatMessage {
    string role
    string content
    string name
    string tool_calls
    string tool_call_id
    string provider_specific_fields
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
  ChatCompletionChoice }o--|| ChatMessage : message
  ChatCompletionResponse ||--o{ ChatCompletionChoice : choices
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `index` | `int` | yes | — | — | — |
| `message` | `ChatMessage` | yes | — | — | [ChatMessage](chatmessage.md) (many → 1) |
| `finish_reason` | `str | None` | yes | — | — | — |

## Outbound relations

- `message` → [ChatMessage](chatmessage.md) (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

## Inbound relations

- [ChatCompletionResponse](chatcompletionresponse.md) via `choices` (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
