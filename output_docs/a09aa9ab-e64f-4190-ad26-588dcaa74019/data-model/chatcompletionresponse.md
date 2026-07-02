# Entity — `ChatCompletionResponse`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:345` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ChatCompletionResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ChatCompletionResponse plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ChatCompletionResponse {
    string id
    string object
    int created
    string model
    string choices
    string usage
    string agentic_metadata
  }
  ChatCompletionChoice {
    int index
    string message
    string finish_reason
  }
  ChatCompletionUsage {
    int prompt_tokens
    int completion_tokens
    int total_tokens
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
  ChatCompletionResponse ||--o{ ChatCompletionChoice : choices
  ChatCompletionResponse }o--|| ChatCompletionUsage : usage
  ChatCompletionResponse }o--|| AgenticMetadata : agentic_metadata
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `object` | `str` | yes | — | — | — |
| `created` | `int` | yes | — | — | — |
| `model` | `str` | yes | — | — | — |
| `choices` | `list[ChatCompletionChoice]` | yes | — | — | [ChatCompletionChoice](chatcompletionchoice.md) (1 → many) |
| `usage` | `ChatCompletionUsage | None` | yes | — | — | [ChatCompletionUsage](chatcompletionusage.md) (many → 1) |
| `agentic_metadata` | `AgenticMetadata | None` | yes | — | — | [AgenticMetadata](agenticmetadata.md) (many → 1) |

## Outbound relations

- `choices` → [ChatCompletionChoice](chatcompletionchoice.md) (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- `usage` → [ChatCompletionUsage](chatcompletionusage.md) (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- `agentic_metadata` → [AgenticMetadata](agenticmetadata.md) (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/completions](../api-reference/routes/post__completions.md) | response 200 | `src/reinvention_ai_integration_hub/routers/chat.py:148` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
