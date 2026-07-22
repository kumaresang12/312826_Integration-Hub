# `POST` `/v1/agents/{agent_id}/deactivate`

_Source: `tests/agent_registry_app.py:289` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::deactivate_agent`_

**Deactivate an agent (soft delete)**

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

---

See also: [Sequence flow](../../flows/post__v1_agents_agent_id_deactivate.md) — call-graph walk from this handler with participant attribution.
