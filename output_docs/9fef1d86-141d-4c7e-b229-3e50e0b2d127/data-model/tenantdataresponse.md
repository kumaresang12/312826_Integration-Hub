# Entity — `TenantDataResponse`

_Source: `spikes/SHARED-001/api/main.py:28` · Qualified name: `spikes/SHARED-001/api/main.py::TenantDataResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `success` | `bool` | no | — | — | — |
| `tenant_id` | `str` | no | — | — | — |
| `region` | `str` | no | — | — | — |
| `data` | `Optional[Dict[str, Any]]` | yes | — | — | — |
| `error` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/api/tenant/{tenant_id}/data](../api-reference/routes/get__api_tenant_tenant_id_data.md) | response 200 | `spikes/SHARED-001/api/main.py:47` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
