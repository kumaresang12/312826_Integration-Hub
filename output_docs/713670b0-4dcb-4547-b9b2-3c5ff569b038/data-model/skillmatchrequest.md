# Entity — `SkillMatchRequest`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:435` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `skills` | `List[str]` | no | — | — | — |
| `inputModes` | `Optional[List[str]]` | yes | — | — | — |
| `outputModes` | `Optional[List[str]]` | yes | — | — | — |
| `requireAll` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/v1/a2a/match/skills](../api-reference/routes/post__v1_a2a_match_skills.md) | request body | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
