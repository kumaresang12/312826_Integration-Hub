# `PATCH` `/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/routers/agents.py:183` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/agents.py::update_agent_status`_

**Enable or disable an agent by agent_id.**

Send any combination of `is_active` and/or `enabled` to update agent status.
    At least one field must be provided.
    Returns 404 if the agent does not exist or belongs to a different tenant.

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `agent_id` | `path` | `str` | yes | — | — |
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |

## Request body

Type: [`AgentStatusUpdate`](../../data-model/agentstatusupdate.md)

| Field | Type | Required |
|---|---|---|
| `is_active` | `Optional[bool]` | no |
| `enabled` | `Optional[bool]` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `404` | — | Not found |
| `422` | — | Validation error |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(422)`
- `HTTPException(500)`

---

See also: [Sequence flow](../../flows/patch__agent_id.md) — call-graph walk from this handler with participant attribution.
