# Entity — `Step`

_Source: `spikes/HUB-001/backend/app/schemas/plan_schema.py:8` · Qualified name: `spikes/HUB-001/backend/app/schemas/plan_schema.py::Step` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_Step plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  Step {
    string id
    string name
    string description
    string action
    string config
  }
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  Plan ||--o{ Step : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `name` | `str` | yes | — | — | — |
| `description` | `str` | yes | — | — | — |
| `action` | `str` | yes | — | — | — |
| `config` | `Dict[str, Any]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [Plan](plan.md) via `steps` (1 → many) — `spikes/HUB-001/backend/app/schemas/plan_schema.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
