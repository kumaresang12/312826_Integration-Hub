# Entity — `AgentRegistry`

_Source: `src/reinvention_ai_integration_hub/models/agent_registry.py:109` · Qualified name: `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistry` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agent_id` | `str` | yes | — | — | — |
| `tenant_id` | `Optional[str]` | yes | — | — | — |
| `agent_name` | `str` | yes | — | — | — |
| `display_name` | `Optional[str]` | yes | — | — | — |
| `agent_type` | `AgentType` | yes | — | — | — |
| `provider` | `AgentProvider` | yes | — | — | — |
| `url` | `Optional[str]` | yes | — | — | — |
| `protocol_version` | `Optional[str]` | yes | — | — | — |
| `agent_card` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `runtime` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `skills` | `Optional[List[Dict[str, Any]]]` | yes | — | — | — |
| `supported_input_modes` | `Optional[List[str]]` | yes | — | — | — |
| `supported_output_modes` | `Optional[List[str]]` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `version` | `str` | yes | — | — | — |
| `tags` | `Optional[List[str]]` | yes | — | — | — |
| `dependencies` | `Optional[List[str]]` | yes | — | — | — |
| `agent_metadata` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `marketplace_info` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `status` | `Optional[str]` | yes | — | — | — |
| `enabled` | `bool` | yes | — | — | — |
| `is_active` | `bool` | yes | — | — | — |
| `registered_at` | `Optional[datetime]` | yes | — | — | — |
| `last_executed_at` | `Optional[datetime]` | yes | — | — | — |
| `created_at` | `Optional[datetime]` | yes | — | — | — |
| `updated_at` | `Optional[datetime]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/v1/agents](../api-reference/routes/get__v1_agents.md) | response 200 | `tests/agent_registry_app.py:133` |
| `GET` | [/v1/agents/type/framework](../api-reference/routes/get__v1_agents_type_framework.md) | response 200 | `tests/agent_registry_app.py:202` |
| `GET` | [/v1/agents/type/hyperscalar](../api-reference/routes/get__v1_agents_type_hyperscalar.md) | response 200 | `tests/agent_registry_app.py:185` |
| `GET` | [/v1/agents/{agent_id}](../api-reference/routes/get__v1_agents_agent_id.md) | response 200 | `tests/agent_registry_app.py:162` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
