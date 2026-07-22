# `POST` `/completions/stream`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:282` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions_stream`_

**Create streaming chat completion with MCP backend (Server-Sent Events).**

**Tags:** `completions`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |

## Request body

Type: [`ChatCompletionRequest`](../../data-model/chatcompletionrequest.md)

| Field | Type | Required |
|---|---|---|
| `model` | `str | None` | no |
| `messages` | `list[ChatMessage]` | no |
| `temperature` | `float | None` | no |
| `top_p` | `float | None` | no |
| `n` | `int | None` | no |
| `stream` | `bool | None` | no |
| `stop` | `str | list[str] | None` | no |
| `max_tokens` | `int | None` | no |
| `presence_penalty` | `float | None` | no |
| `frequency_penalty` | `float | None` | no |
| `user` | `str | None` | no |
| `documents` | `list[DocumentReference] | None` | no |
| `chat_id` | `str | None` | no |
| `conversation_id` | `str | None` | no |
| `tool_choice` | `str | None` | no |
| `agentic_mode` | `bool` | no |
| `planning_mode` | `bool` | no |
| `presigned_urls` | `list[str] | None` | no |
| `journey_builder_mode` | `str | None` | no |
| `ask_mode` | `bool` | no |
| `itsm_mode` | `bool` | no |
| `workflow_ask_mode` | `bool` | no |
| `workflow_journey_id` | `str | None` | no |
| `active_skill` | `str | None` | no |
| `workflow_id` | `str | None` | no |
| `conversation_summary` | `ConversationSummary | None` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__completions_stream.md) — call-graph walk from this handler with participant attribution.
