# `GET` `/.well-known/agent-card.json`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_litellm`_

**LiteLLM-compatible A2A discovery endpoint.**

This endpoint follows the LiteLLM A2A Gateway specification for agent discovery.
    It returns the same Agent Card format as the standard A2A endpoint.
    
    Reference: https://docs.litellm.ai/docs/a2a_gateway
    
    Usage: GET /.well-known/agent-card.json?agentId=aws-bedrock-001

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

See also: [Sequence flow](../../flows/get__well_known_agent_card_json.md) — call-graph walk from this handler with participant attribution.
