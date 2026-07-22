# `GET` `/v1/a2a/agents/{agent_id}/skills`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_skills`_

**Get the skills for a specific agent.**

"Get the list of skills for a specific agent."

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `agent_id` | `path` | `str` | yes | — | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`A2AAgentSkill`](../../data-model/a2aagentskill.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__v1_a2a_agents_agent_id_skills.md) — call-graph walk from this handler with participant attribution.
