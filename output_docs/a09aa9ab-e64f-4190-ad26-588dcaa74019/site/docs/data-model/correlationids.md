# Entity — `CorrelationIds`

_Source: `spikes/HUB-001/backend/app/schemas/events.py:10` · Qualified name: `spikes/HUB-001/backend/app/schemas/events.py::CorrelationIds` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_CorrelationIds plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  CorrelationIds {
    string tenant_id
    string journey_id
    string workflow_run_id
    string trace_id
  }
  BaseEvent {
    string event_type
    string timestamp
    string correlation_ids
    string payload
  }
  BaseEvent }o--|| CorrelationIds : correlation_ids
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `tenant_id` | `str` | yes | — | — | — |
| `journey_id` | `str` | yes | — | — | — |
| `workflow_run_id` | `str` | yes | — | — | — |
| `trace_id` | `str` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [BaseEvent](baseevent.md) via `correlation_ids` (many → 1) — `spikes/HUB-001/backend/app/schemas/events.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
