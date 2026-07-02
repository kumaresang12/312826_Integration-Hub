# Entity — `StepResultResponse`

_Source: `src/execution_service/models/responses.py:50` · Qualified name: `src/execution_service/models/responses.py::StepResultResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `step_id` | `str` | no | — | — | — |
| `status` | `str` | no | — | — | — |
| `output` | `str | None` | yes | — | — | — |
| `error` | `str | None` | yes | — | — | — |
| `duration_ms` | `int | None` | yes | — | — | — |
| `agent_used` | `str | None` | yes | — | — | — |
| `started_at` | `datetime | None` | yes | — | — | — |
| `completed_at` | `datetime | None` | yes | — | — | — |
| `events` | `list[dict[str, Any]]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/{journey_id}/steps/{step_id}](../api-reference/routes/get__journey_id_steps_step_id.md) | response 200 | `src/execution_service/routers/steps.py:20` |
| `PUT` | [/{journey_id}/steps/{step_id}/output](../api-reference/routes/put__journey_id_steps_step_id_output.md) | response 200 | `src/execution_service/routers/steps.py:65` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
