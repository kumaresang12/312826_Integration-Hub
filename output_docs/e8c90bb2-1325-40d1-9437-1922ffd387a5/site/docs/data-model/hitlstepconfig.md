# Entity — `HITLStepConfig`

_Source: `src/execution_service/executor/models.py:295` · Qualified name: `src/execution_service/executor/models.py::HITLStepConfig` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `requires_approval` | `bool` | yes | — | — | — |
| `approval_mode` | `Literal["pre", "post"]` | yes | — | — | — |
| `approval_timeout_hours` | `int` | yes | — | — | — |
| `prompt` | `str | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
