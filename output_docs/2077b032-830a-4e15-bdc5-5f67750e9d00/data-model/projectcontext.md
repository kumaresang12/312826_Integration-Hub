# Entity — `ProjectContext`

_Source: `src/reinvention_ai_integration_hub/models/context_builder.py:364` · Qualified name: `src/reinvention_ai_integration_hub/models/context_builder.py::ProjectContext` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ProjectContext plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ProjectDocument {
    string ingestion_id
  }
  ProjectContext ||--o{ ProjectDocument : documents
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `project_name` | `str` | yes | — | — | — |
| `project_id` | `str` | yes | — | — | — |
| `project_description` | `str` | yes | — | — | — |
| `client` | `str` | yes | — | — | — |
| `industry` | `list[str]` | yes | — | — | — |
| `documents` | `list[ProjectDocument]` | yes | — | — | [ProjectDocument](projectdocument.md) (1 → many) |
| `type` | `str` | yes | — | — | — |
| `github_url` | `str` | yes | — | — | — |
| `github_branch` | `str` | yes | — | — | — |
| `github_token` | `str` | yes | — | — | — |
| `output_doc_branch` | `str` | yes | — | — | — |
| `atr_canvas_conversation_id` | `str` | yes | — | — | — |
| `analysis_period` | `str` | yes | — | — | — |
| `application` | `str` | yes | — | — | — |

## Outbound relations

- `documents` → [ProjectDocument](projectdocument.md) (1 → many) — `src/reinvention_ai_integration_hub/models/context_builder.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
