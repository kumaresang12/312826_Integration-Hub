# `GET` `/v1/a2a/agents`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents`_

**Discover agents based on A2A criteria.**

This endpoint allows capability-based discovery of agents, matching the A2A
    Protocol pattern for finding suitable agents for a task.

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `skill` | `query` | `Optional[str]` | no | `None` | — |
| `tags` | `query` | `Optional[str]` | no | `None` | — |
| `inputModes` | `query` | `Optional[str]` | no | `None` | — |
| `outputModes` | `query` | `Optional[str]` | no | `None` | — |
| `streaming` | `query` | `Optional[bool]` | no | `None` | — |
| `provider` | `query` | `Optional[str]` | no | `None` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | [`AgentDiscoveryResult`](../../data-model/agentdiscoveryresult.md) | Successful response |

---

See also: [Sequence flow](../../flows/get__v1_a2a_agents.md) — call-graph walk from this handler with participant attribution.
