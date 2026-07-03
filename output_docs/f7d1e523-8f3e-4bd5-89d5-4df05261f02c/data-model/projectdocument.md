# Entity — `ProjectDocument`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:355` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::ProjectDocument` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ProjectDocument plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ProjectDocument {
    string ingestion_id
  }
  ChatContext {
    string documents
  }
  ProjectContext {
    string project_name
    string project_id
    string project_description
    string client
    string industry
    string documents
    string type
    string github_url
  }
  ChatContext ||--o{ ProjectDocument : documents
  ProjectContext ||--o{ ProjectDocument : documents
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `ingestion_id` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ChatContext](chatcontext.md) via `documents` (1 → many) — `src/reinvention_ai_integration_hub/models/context_builder.py`
- [ProjectContext](projectcontext.md) via `documents` (1 → many) — `src/reinvention_ai_integration_hub/models/context_builder.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
