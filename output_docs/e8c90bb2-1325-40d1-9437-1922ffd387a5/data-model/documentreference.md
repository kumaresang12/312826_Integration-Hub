# Entity — `DocumentReference`

_Source: `src/reinvention_ai_integration_hub/models/chat_completion.py:140` · Qualified name: `src/reinvention_ai_integration_hub/models/chat_completion.py::DocumentReference` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_DocumentReference plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  DocumentReference {
    string ingestion_id
    string document_name
    string document_type
  }
  ChatCompletionRequest {
    string model
    string messages
    string temperature
    string top_p
    string n
    string stream
    string stop
    string max_tokens
  }
  ChatCompletionRequest ||--o{ DocumentReference : documents
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `ingestion_id` | `str` | yes | — | — | — |
| `document_name` | `str | None` | yes | — | — | — |
| `document_type` | `str | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ChatCompletionRequest](chatcompletionrequest.md) via `documents` (1 → many) — `src/reinvention_ai_integration_hub/models/chat_completion.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
