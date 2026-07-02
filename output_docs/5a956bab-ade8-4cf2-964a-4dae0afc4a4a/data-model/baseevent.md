# Entity — `BaseEvent`

_Source: `spikes/HUB-001/backend/app/schemas/events.py:38` · Qualified name: `spikes/HUB-001/backend/app/schemas/events.py::BaseEvent` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_BaseEvent plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  BaseEvent {
    string event_type
    string timestamp
    string correlation_ids
    string payload
  }
  CorrelationIds {
    string tenant_id
    string journey_id
    string workflow_run_id
    string trace_id
  }
  BaseEvent }o--|| CorrelationIds : correlation_ids
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `event_type` | `EventType` | yes | — | — | — |
| `timestamp` | `str` | yes | — | — | — |
| `correlation_ids` | `CorrelationIds` | yes | — | — | [CorrelationIds](correlationids.md) (many → 1) |
| `payload` | `Dict[str, Any]` | yes | — | — | — |

## Outbound relations

- `correlation_ids` → [CorrelationIds](correlationids.md) (many → 1) — `spikes/HUB-001/backend/app/schemas/events.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
