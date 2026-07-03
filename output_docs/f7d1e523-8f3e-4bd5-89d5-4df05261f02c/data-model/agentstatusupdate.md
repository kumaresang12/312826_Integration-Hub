# Entity — `AgentStatusUpdate`

_Source: `src/reinvention_ai_integration_hub/routers/agents.py:19` · Qualified name: `src/reinvention_ai_integration_hub/routers/agents.py::AgentStatusUpdate` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `is_active` | `Optional[bool]` | yes | — | — | — |
| `enabled` | `Optional[bool]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `PATCH` | [/{agent_id}](../api-reference/routes/patch__agent_id.md) | request body | `src/reinvention_ai_integration_hub/routers/agents.py:183` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
