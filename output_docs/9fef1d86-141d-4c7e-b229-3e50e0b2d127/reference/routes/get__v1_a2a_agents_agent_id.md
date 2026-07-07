# `GET` `/v1/a2a/agents/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id`_

**Get the A2A Agent Card for a specific agent by ID.**

"Get the full A2A Agent Card for a specific agent."

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `agent_id` | `path` | `str` | yes | — | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`A2AAgentCard`](../../data-model/a2aagentcard.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__v1_a2a_agents_agent_id.md) — call-graph walk from this handler with participant attribution.
