# `GET` `/.well-known/agent.json`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card`_

**A2A standard discovery endpoint.**

Returns the Agent Card for the specified agent, following the A2A Protocol
    specification for agent discovery.
    
    Usage: GET /.well-known/agent.json?agentId=aws-bedrock-001

**Tags:** `.well-known`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `agentId` | `query` | `str` | yes | `Query(...` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`A2AAgentCard`](../../data-model/a2aagentcard.md) | Successful response |
| `404` | — | Not found |

## Raised exceptions
- `HTTPException(404)`

---

See also: [Sequence flow](../../flows/get__well_known_agent_json.md) — call-graph walk from this handler with participant attribution.
