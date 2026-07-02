# `POST` `/v1/agents/{agent_id}/activate`

_Source: `tests/agent_registry_app.py:312` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::activate_agent`_

**Activate an agent**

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
| `200` | `dict` | Successful response |
| `404` | — | Not found |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(500)`
