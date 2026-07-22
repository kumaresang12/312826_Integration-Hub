# Entity — `ChatContext`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:533` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::ChatContext` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ChatContext plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ChatContext {
    string documents
  }
  ProjectDocument {
    string ingestion_id
  }
  ChatContext ||--o{ ProjectDocument : documents
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `documents` | `list[ProjectDocument]` | yes | — | — | [ProjectDocument](projectdocument.md) (1 → many) |

## Outbound relations

- `documents` → [ProjectDocument](projectdocument.md) (1 → many) — `src/reinvention_ai_integration_hub/models/context_builder.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
