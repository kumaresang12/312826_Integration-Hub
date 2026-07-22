# `GET` `/v1/agents`

_Source: `tests/agent_registry_app.py:133` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::get_all_agents`_

**Get all agents from the registry**

Query Parameters:
        - active_only: Return only active agents (default: true)
        - agent_type: Filter by agent type (hyperscalar or framework)
        - provider: Filter by provider (aws_bedrock, azure_ai_foundry, etc.)

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `active_only` | `query` | `bool` | no | `True` | — |

## Request body

Type: `Optional[str]`

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`AgentRegistry`](../../data-model/agentregistry.md) | Successful response |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/get__v1_agents.md) — call-graph walk from this handler with participant attribution.
