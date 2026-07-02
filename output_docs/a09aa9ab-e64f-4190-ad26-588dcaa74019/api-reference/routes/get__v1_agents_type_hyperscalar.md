# `GET` `/v1/agents/type/hyperscalar`

_Source: `tests/agent_registry_app.py:185` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::get_hyperscalar_agents`_

**Get all hyperscalar agents (AWS Bedrock, Azure AI Foundry, GCP Agent)**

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

See also: [Sequence flow](../../flows/get__v1_agents_type_hyperscalar.md) — call-graph walk from this handler with participant attribution.
