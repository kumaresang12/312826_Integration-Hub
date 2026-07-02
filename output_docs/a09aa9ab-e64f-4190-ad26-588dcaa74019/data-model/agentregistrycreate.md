# Entity — `AgentRegistryCreate`

_Source: `src/reinvention_ai_integration_hub/models/agent_registry.py:192` · Qualified name: `src/reinvention_ai_integration_hub/models/agent_registry.py::AgentRegistryCreate` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agent_id` | `str` | yes | — | — | — |
| `tenant_id` | `str` | yes | — | — | — |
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
| `metadata` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `marketplace_info` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `status` | `Optional[str]` | yes | — | — | — |
| `enabled` | `bool` | yes | — | — | — |
| `is_active` | `bool` | yes | — | — | — |
| `registered_at` | `Optional[datetime]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/v1/agents](../api-reference/routes/post__v1_agents.md) | request body | `tests/agent_registry_app.py:219` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
