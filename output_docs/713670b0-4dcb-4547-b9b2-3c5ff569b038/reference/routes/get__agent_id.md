# `GET` `/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/routers/agents.py:37` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/agents.py::get_agent`_

**Return full agent details for a given agent_id.**

Used by the UI to display agent information for agents referenced
    in the slim execution payload (which carries only agentId).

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

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__agent_id.md) — call-graph walk from this handler with participant attribution.
