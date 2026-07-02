# Entity — `SendJourneyInputRequest`

_Source: `src/execution_service/models/requests.py:75` · Qualified name: `src/execution_service/models/requests.py::SendJourneyInputRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `signal` | `str` | yes | — | — | — |
| `step_id` | `str | None` | yes | — | — | — |
| `comment` | `str | None` | yes | — | — | — |
| `payload` | `dict[str, Any] | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/{journey_id}/input](../api-reference/routes/post__journey_id_input.md) | request body | `src/execution_service/routers/input.py:24` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
