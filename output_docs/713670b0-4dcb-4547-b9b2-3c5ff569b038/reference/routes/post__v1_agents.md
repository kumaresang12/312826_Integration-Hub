# `POST` `/v1/agents`

_Source: `tests/agent_registry_app.py:219` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::create_agent`_

**Create a new agent in the registry**

Request Body: AgentRegistryCreate model

**Tags:** `v1`

## Request body

Type: [`AgentRegistryCreate`](../../data-model/agentregistrycreate.md)

| Field | Type | Required |
|---|---|---|
| `agent_id` | `str` | no |
| `tenant_id` | `str` | no |
| `agent_name` | `str` | no |
| `display_name` | `Optional[str]` | no |
| `agent_type` | `AgentType` | no |
| `provider` | `AgentProvider` | no |
| `url` | `Optional[str]` | no |
| `protocol_version` | `Optional[str]` | no |
| `agent_card` | `Optional[Dict[str, Any]]` | no |
| `runtime` | `Optional[Dict[str, Any]]` | no |
| `skills` | `Optional[List[Dict[str, Any]]]` | no |
| `supported_input_modes` | `Optional[List[str]]` | no |
| `supported_output_modes` | `Optional[List[str]]` | no |
| `description` | `Optional[str]` | no |
| `version` | `str` | no |
| `tags` | `Optional[List[str]]` | no |
| `dependencies` | `Optional[List[str]]` | no |
| `metadata` | `Optional[Dict[str, Any]]` | no |
| `marketplace_info` | `Optional[Dict[str, Any]]` | no |
| `status` | `Optional[str]` | no |
| `enabled` | `bool` | no |
| `is_active` | `bool` | no |
| `registered_at` | `Optional[datetime]` | no |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | `dict` | Successful response |
| `500` | — | Internal server error |

## Raised exceptions
- `HTTPException(500)`
