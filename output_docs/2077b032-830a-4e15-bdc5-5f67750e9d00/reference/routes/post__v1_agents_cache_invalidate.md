# `POST` `/v1/agents/cache/invalidate`

_Source: `tests/agent_registry_app.py:349` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::invalidate_cache`_

**Manually invalidate the agent registry cache**

**Tags:** `v1`

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | `dict` | Successful response |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(500)`
