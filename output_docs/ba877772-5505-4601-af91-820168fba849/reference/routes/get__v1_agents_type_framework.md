# `GET` `/v1/agents/type/framework`

_Source: `tests/agent_registry_app.py:202` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::get_framework_agents`_

**Get all framework agents (LangGraph, CrewAI)**

Query Parameters:
        - active_only: Return only active agents (default: true)

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `active_only` | `query` | `bool` | no | `True` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`AgentRegistry`](../../data-model/agentregistry.md) | Successful response |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/get__v1_agents_type_framework.md) — call-graph walk from this handler with participant attribution.
