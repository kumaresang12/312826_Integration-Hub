# Entity — `JourneyRequest`

_Source: `spikes/SHARED-002/services/hub/main.py:14` · Qualified name: `spikes/SHARED-002/services/hub/main.py::JourneyRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `str` | no | — | — | — |
| `action` | `str` | no | — | — | — |
| `payload` | `dict` | no | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/journey](../api-reference/routes/post__journey.md) | request body | `spikes/SHARED-002/services/hub/main.py:25` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
