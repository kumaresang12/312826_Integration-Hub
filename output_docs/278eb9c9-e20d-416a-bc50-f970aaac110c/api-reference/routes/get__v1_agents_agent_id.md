# `GET` `/v1/agents/{agent_id}`

_Source: `tests/agent_registry_app.py:162` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::get_agent_by_id`_

**Get a specific agent by ID**

Path Parameters:
        - agent_id: Agent identifier

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `agent_id` | `path` | `str` | yes | — | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`AgentRegistry`](../../data-model/agentregistry.md) | Successful response |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(500)`
