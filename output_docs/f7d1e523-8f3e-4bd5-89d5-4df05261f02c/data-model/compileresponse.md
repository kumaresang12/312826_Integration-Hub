# Entity — `CompileResponse`

_Source: `spikes/HUB-002/mcp-server/schemas.py:47` · Qualified name: `spikes/HUB-002/mcp-server/schemas.py::CompileResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `journeyId` | `str` | yes | — | — | — |
| `status` | `str` | yes | — | — | — |
| `message` | `str` | yes | — | — | — |
| `stepCount` | `int` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/api/journey/compile](../api-reference/routes/post__api_journey_compile.md) | response 200 | `spikes/HUB-002/rest-api/server.py:45` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
