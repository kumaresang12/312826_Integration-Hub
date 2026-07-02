# `POST` `/cache/invalidate`

_Source: `src/reinvention_ai_integration_hub/routers/chat.py:448` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/chat.py::invalidate_chat_cache`_

**Invalidate Redis cache entries for chat completions.**

**Tags:** `cache`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |
| `cache_key` | `query` | `str | None` | no | `None` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |

---

See also: [Sequence flow](../../flows/post__cache_invalidate.md) — call-graph walk from this handler with participant attribution.
