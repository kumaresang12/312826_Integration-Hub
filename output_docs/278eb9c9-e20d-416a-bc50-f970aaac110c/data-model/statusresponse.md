# Entity — `StatusResponse`

_Source: `spikes/HUB-002/mcp-server/schemas.py:79` · Qualified name: `spikes/HUB-002/mcp-server/schemas.py::StatusResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `runId` | `str` | yes | — | — | — |
| `journeyId` | `str` | yes | — | — | — |
| `status` | `RunStatus` | yes | — | — | — |
| `progress` | `float` | yes | — | — | — |
| `currentStep` | `Optional[str]` | yes | — | — | — |
| `currentStepName` | `Optional[str]` | yes | — | — | — |
| `completedSteps` | `int` | yes | — | — | — |
| `totalSteps` | `int` | yes | — | — | — |
| `error` | `Optional[str]` | yes | — | — | — |
| `startedAt` | `Optional[str]` | yes | — | — | — |
| `completedAt` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/api/journey/status/{runId}](../api-reference/routes/get__api_journey_status_runid.md) | response 200 | `spikes/HUB-002/rest-api/server.py:217` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
