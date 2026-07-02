# Entity — `ProgressNotification`

_Source: `spikes/HUB-002/mcp-server/schemas.py:98` · Qualified name: `spikes/HUB-002/mcp-server/schemas.py::ProgressNotification` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `runId` | `str` | yes | — | — | — |
| `progress` | `float` | yes | — | — | — |
| `currentStep` | `str` | yes | — | — | — |
| `currentStepName` | `str` | yes | — | — | — |
| `message` | `str` | yes | — | — | — |
| `timestamp` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
