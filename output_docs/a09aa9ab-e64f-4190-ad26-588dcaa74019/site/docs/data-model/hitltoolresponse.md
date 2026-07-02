# Entity — `HITLToolResponse`

_Source: `src/execution_service/executor/models.py:330` · Qualified name: `src/execution_service/executor/models.py::HITLToolResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `execution_id` | `str` | yes | — | — | — |
| `step_id` | `str` | yes | — | — | — |
| `tool_name` | `str` | yes | — | — | — |
| `tool_index` | `int | None` | yes | — | — | — |
| `scenario` | `str` | yes | — | — | — |
| `selected_value` | `Any | None` | yes | — | — | — |
| `provided_inputs` | `dict[str, Any]` | yes | — | — | — |
| `file_content` | `bytes | None` | yes | — | — | — |
| `file_name` | `str | None` | yes | — | — | — |
| `content_type` | `str | None` | yes | — | — | — |
| `user_message` | `str | None` | yes | — | — | — |
| `decision` | `str | None` | yes | — | — | — |
| `comment` | `str | None` | yes | — | — | — |
| `timestamp` | `datetime` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
