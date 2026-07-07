# Entity — `PlanMetadata`

_Source: `spikes/HUB-001/backend/app/schemas/plan_schema.py:30` · Qualified name: `spikes/HUB-001/backend/app/schemas/plan_schema.py::PlanMetadata` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_PlanMetadata plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  PlanMetadata {
    string version
    string author
    string created
    string schema_version
  }
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  Plan }o--|| PlanMetadata : metadata
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `version` | `str` | yes | — | — | — |
| `author` | `Optional[str]` | yes | — | — | — |
| `created` | `Optional[str]` | yes | — | — | — |
| `schema_version` | `Optional[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [Plan](plan.md) via `metadata` (many → 1) — `spikes/HUB-001/backend/app/schemas/plan_schema.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
