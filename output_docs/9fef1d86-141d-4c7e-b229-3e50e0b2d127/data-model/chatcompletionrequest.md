# Entity — `ChatCompletionRequest`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:201` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::ChatCompletionRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ChatCompletionRequest plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ChatMessage {
    string role
    string content
    string name
    string tool_calls
    string tool_call_id
    string provider_specific_fields
  }
  DocumentReference {
    string ingestion_id
    string document_name
    string document_type
  }
  ConversationSummary {
    string summary
    string recent_messages
    string current_prompt
  }
  ChatCompletionRequest ||--o{ ChatMessage : messages
  ChatCompletionRequest ||--o{ DocumentReference : documents
  ChatCompletionRequest }o--|| ConversationSummary : conversation_summary
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `model` | `str | None` | yes | — | — | — |
| `messages` | `list[ChatMessage]` | yes | — | — | [ChatMessage](chatmessage.md) (1 → many) |
| `temperature` | `float | None` | yes | — | — | — |
| `top_p` | `float | None` | yes | — | — | — |
| `n` | `int | None` | yes | — | — | — |
| `stream` | `bool | None` | yes | — | — | — |
| `stop` | `str | list[str] | None` | yes | — | — | — |
| `max_tokens` | `int | None` | yes | — | — | — |
| `presence_penalty` | `float | None` | yes | — | — | — |
| `frequency_penalty` | `float | None` | yes | — | — | — |
| `user` | `str | None` | yes | — | — | — |
| `documents` | `list[DocumentReference] | None` | yes | — | — | [DocumentReference](documentreference.md) (1 → many) |
| `chat_id` | `str | None` | yes | — | — | — |
| `conversation_id` | `str | None` | yes | — | — | — |
| `tool_choice` | `str | None` | yes | — | — | — |
| `agentic_mode` | `bool` | yes | — | — | — |
| `planning_mode` | `bool` | yes | — | — | — |
| `presigned_urls` | `list[str] | None` | yes | — | — | — |
| `journey_builder_mode` | `str | None` | yes | — | — | — |
| `ask_mode` | `bool` | yes | — | — | — |
| `itsm_mode` | `bool` | yes | — | — | — |
| `workflow_ask_mode` | `bool` | yes | — | — | — |
| `workflow_journey_id` | `str | None` | yes | — | — | — |
| `active_skill` | `str | None` | yes | — | — | — |
| `workflow_id` | `str | None` | yes | — | — | — |
| `conversation_summary` | `ConversationSummary | None` | yes | — | — | [ConversationSummary](conversationsummary.md) (many → 1) |

## Outbound relations

- `messages` → [ChatMessage](chatmessage.md) (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- `documents` → [DocumentReference](documentreference.md) (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`
- `conversation_summary` → [ConversationSummary](conversationsummary.md) (many → 1) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/completions/stream](../api-reference/routes/post__completions_stream.md) | request body | `src/reinvention_ai_integration_hub/routers/chat.py:282` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
