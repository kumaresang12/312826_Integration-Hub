# Entity — `AskModeResult`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:577` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::AskModeResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `formatted_context` | `str` | yes | — | — | — |
| `has_context` | `bool` | yes | — | — | — |
| `search_attempted` | `bool` | yes | — | — | — |
| `avg_similarity` | `float` | yes | — | — | — |
| `max_similarity` | `float` | yes | — | — | — |
| `total_chunks` | `int` | yes | — | — | — |
| `source_names` | `list[str]` | yes | — | — | — |
| `entities` | `list[dict[str, Any]]` | yes | — | — | — |
| `resolved_skill` | `str | None` | yes | — | — | — |
| `resolved_event_source` | `str | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
