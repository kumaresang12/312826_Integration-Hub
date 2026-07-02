# Entity — `MetadataContext`

_Source: `src/reinvention_ai_integration_hub/helpers/metadata_builder.py:12` · Qualified name: `src/reinvention_ai_integration_hub/helpers/metadata_builder.py::MetadataContext` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `str` | no | — | — | — |
| `transaction_id` | `Optional[str]` | yes | — | — | — |
| `product_caller` | `Optional[str]` | yes | — | — | — |
| `model` | `Optional[str]` | yes | — | — | — |
| `session_id` | `str` | yes | — | — | — |
| `custom_fields` | `Dict[str, Any]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
