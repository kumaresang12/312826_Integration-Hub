# Entity — `JourneyStateResponse`

_Source: `src/execution_service/models/responses.py:26` · Qualified name: `src/execution_service/models/responses.py::JourneyStateResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `journey_id` | `str` | no | — | — | — |
| `status` | `str` | no | — | — | — |
| `current_step` | `str | None` | yes | — | — | — |
| `steps_completed` | `int` | yes | — | — | — |
| `steps_failed` | `int` | yes | — | — | — |
| `steps_skipped` | `int` | yes | — | — | — |
| `total_steps` | `int` | yes | — | — | — |
| `awaiting_selection` | `bool` | yes | — | — | — |
| `awaiting_approval_for` | `str | None` | yes | — | — | — |
| `indicative_context` | `dict[str, Any] | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/{journey_id}](../api-reference/routes/get__journey_id.md) | response 200 | `src/execution_service/routers/journeys.py:100` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
