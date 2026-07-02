# Entity — `RetrievedContext`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:546` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::RetrievedContext` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `source_name` | `str` | no | — | — | — |
| `classification_context` | `str` | no | — | — | — |
| `chunks` | `list[dict[str, Any]]` | yes | — | — | — |
| `total_results` | `int` | yes | — | — | — |
| `search_query` | `str` | yes | — | — | — |
| `requires_synthesis` | `bool` | yes | — | — | — |
| `error` | `str | None` | yes | — | — | — |
| `entities` | `list[dict[str, Any]]` | yes | — | — | — |
| `llm_response` | `str | None` | yes | — | — | — |
| `selected_sa` | `str | None` | yes | — | — | — |
| `sa_plan` | `list[dict[str, Any]]` | yes | — | — | — |
| `method_one_retrieval` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
