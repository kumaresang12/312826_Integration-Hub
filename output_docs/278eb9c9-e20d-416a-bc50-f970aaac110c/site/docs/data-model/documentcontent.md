# Entity — `DocumentContent`

_Source: `src/reinvention_ai_integration_hub/services/document_retrieval_service.py:27` · Qualified name: `src/reinvention_ai_integration_hub/services/document_retrieval_service.py::DocumentContent` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `ingestion_id` | `str` | no | — | — | — |
| `document_name` | `Optional[str]` | yes | — | — | — |
| `document_type` | `Optional[str]` | yes | — | — | — |
| `content` | `str  # Extracted text content from the document` | no | — | — | — |
| `metadata` | `Optional[dict]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
