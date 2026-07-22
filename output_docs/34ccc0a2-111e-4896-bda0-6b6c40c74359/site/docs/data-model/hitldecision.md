# Entity — `HITLDecision`

_Source: `src/execution_service/executor/models.py:325` · Qualified name: `src/execution_service/executor/models.py::HITLDecision` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `step_id` | `str` | yes | — | — | — |
| `decision` | `Literal["approved", "rejected", "timeout"]` | yes | — | — | — |
| `approved_by` | `str | None` | yes | — | — | — |
| `comment` | `str | None` | yes | — | — | — |
| `timestamp` | `datetime` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
