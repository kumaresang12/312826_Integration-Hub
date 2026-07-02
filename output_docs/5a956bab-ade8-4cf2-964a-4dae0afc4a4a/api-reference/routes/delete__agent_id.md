# `DELETE` `/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/routers/agents.py:151` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/agents.py::delete_agent`_

**Permanently delete an agent from the registry by agent_id.**

Returns 404 if the agent does not exist or belongs to a different tenant.

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `agent_id` | `path` | `str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/delete__agent_id.md) — call-graph walk from this handler with participant attribution.
