# `PATCH` `/v1/agents/{agent_id}`

_Source: `tests/agent_registry_app.py:241` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::update_agent`_

**Update an existing agent**

Path Parameters:
        - agent_id: Agent identifier
    
    Request Body: AgentRegistryUpdate model (partial update)

**Tags:** `v1`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `agent_id` | `path` | `str` | yes | — | — |

## Request body

Type: [`AgentRegistryUpdate`](../../data-model/agentregistryupdate.md)

| Field | Type | Required |
|---|---|---|
| `tenant_id` | `Optional[str]` | no |
| `agent_name` | `Optional[str]` | no |
| `display_name` | `Optional[str]` | no |
| `agent_type` | `Optional[AgentType]` | no |
| `provider` | `Optional[AgentProvider]` | no |
| `url` | `Optional[str]` | no |
| `protocol_version` | `Optional[str]` | no |
| `agent_card` | `Optional[Dict[str, Any]]` | no |
| `runtime` | `Optional[Dict[str, Any]]` | no |
| `skills` | `Optional[List[Dict[str, Any]]]` | no |
| `supported_input_modes` | `Optional[List[str]]` | no |
| `supported_output_modes` | `Optional[List[str]]` | no |
| `description` | `Optional[str]` | no |
| `version` | `Optional[str]` | no |
| `tags` | `Optional[List[str]]` | no |
| `dependencies` | `Optional[List[str]]` | no |
| `agent_metadata` | `Optional[Dict[str, Any]]` | no |
| `status` | `Optional[str]` | no |
| `enabled` | `Optional[bool]` | no |
| `is_active` | `Optional[bool]` | no |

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

See also: [Sequence flow](../../flows/patch__v1_agents_agent_id.md) — call-graph walk from this handler with participant attribution.
