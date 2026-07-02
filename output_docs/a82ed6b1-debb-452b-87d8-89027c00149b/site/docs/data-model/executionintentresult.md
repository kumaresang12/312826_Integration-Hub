# Entity — `ExecutionIntentResult`

_Source: `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py:31` · Qualified name: `src/reinvention_ai_integration_hub/services/conversation_intent_detector.py::ExecutionIntentResult` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_No relations to render — this entity has no typed relations to other entities in the codebase, and no other entity references it. See the fields table below for its standalone shape._

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `should_execute` | `bool` | no | — | — | — |
| `phases` | `list[str]` | yes | — | — | — |
| `step_ids` | `list[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
