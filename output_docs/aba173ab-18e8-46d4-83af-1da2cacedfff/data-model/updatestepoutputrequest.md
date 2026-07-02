# Entity — `UpdateStepOutputRequest`

_Source: `src/execution_service/models/requests.py:93` · Qualified name: `src/execution_service/models/requests.py::UpdateStepOutputRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `output` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `PUT` | [/{journey_id}/steps/{step_id}/output](../api-reference/routes/put__journey_id_steps_step_id_output.md) | request body | `src/execution_service/routers/steps.py:65` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
