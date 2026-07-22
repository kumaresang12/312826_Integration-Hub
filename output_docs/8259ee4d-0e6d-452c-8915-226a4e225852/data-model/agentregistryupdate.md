# Entity — `AgentRegistryUpdate`

_Source: `src/reinvention_ai_integration_hub/models/agent_registry.py:250` · Qualified name: `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryUpdate` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `Optional[str]` | yes | — | — | — |
| `agent_name` | `Optional[str]` | yes | — | — | — |
| `display_name` | `Optional[str]` | yes | — | — | — |
| `agent_type` | `Optional[AgentType]` | yes | — | — | — |
| `provider` | `Optional[AgentProvider]` | yes | — | — | — |
| `url` | `Optional[str]` | yes | — | — | — |
| `protocol_version` | `Optional[str]` | yes | — | — | — |
| `agent_card` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `runtime` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `skills` | `Optional[List[Dict[str, Any]]]` | yes | — | — | — |
| `supported_input_modes` | `Optional[List[str]]` | yes | — | — | — |
| `supported_output_modes` | `Optional[List[str]]` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `version` | `Optional[str]` | yes | — | — | — |
| `tags` | `Optional[List[str]]` | yes | — | — | — |
| `dependencies` | `Optional[List[str]]` | yes | — | — | — |
| `agent_metadata` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `status` | `Optional[str]` | yes | — | — | — |
| `enabled` | `Optional[bool]` | yes | — | — | — |
| `is_active` | `Optional[bool]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `PATCH` | [/v1/agents/{agent_id}](../api-reference/routes/patch__v1_agents_agent_id.md) | request body | `tests/agent_registry_app.py:241` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
