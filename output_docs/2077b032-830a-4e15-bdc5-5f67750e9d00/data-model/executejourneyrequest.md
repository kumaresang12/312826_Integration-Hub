# Entity — `ExecuteJourneyRequest`

_Source: `src/execution_service/models/requests.py:47` · Qualified name: `src/execution_service/models/requests.py::ExecuteJourneyRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `phase_ids` | `list[str] | None` | yes | — | — | — |
| `step_ids` | `list[str] | None` | yes | — | — | — |
| `presigned_urls` | `list[str] | None` | yes | — | — | — |
| `conversation_summary` | `str | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/{journey_id}/execute/stream](../api-reference/routes/post__journey_id_execute_stream.md) | request body | `src/execution_service/routers/execute.py:178` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
