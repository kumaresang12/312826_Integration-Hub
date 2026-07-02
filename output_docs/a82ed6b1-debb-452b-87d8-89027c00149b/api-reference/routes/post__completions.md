# `POST` `/completions`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:148` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::chat_completions`_

**Create chat completion with MCP backend.**

**Tags:** `completions`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `x_product_caller` | `header` | `str | None` | no | `None` | — |
| `x_transaction_id` | `header` | `str | None` | no | `None` | — |
| `trace_id` | `header` | `str | None` | no | `None` | — |

## Request body

Type: `Response`

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`ChatCompletionResponse`](../../data-model/chatcompletionresponse.md) | Successful response |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/post__completions.md) — call-graph walk from this handler with participant attribution.
