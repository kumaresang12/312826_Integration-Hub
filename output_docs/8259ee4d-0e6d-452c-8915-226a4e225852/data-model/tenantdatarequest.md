# Entity — `TenantDataRequest`

_Source: `spikes/SHARED-001/api/main.py:22` · Qualified name: `spikes/SHARED-001/api/main.py::TenantDataRequest` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `str` | no | — | — | — |
| `region` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/api/test/cross-region-access](../api-reference/routes/post__api_test_cross_region_access.md) | request body | `spikes/SHARED-001/api/main.py:170` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
