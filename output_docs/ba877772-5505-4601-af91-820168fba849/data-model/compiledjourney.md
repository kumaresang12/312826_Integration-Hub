# Entity — `CompiledJourney`

_Source: `spikes/HUB-003/compiler/models.py:83` · Qualified name: `spikes/HUB-003/compiler/models.py::CompiledJourney` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_CompiledJourney plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  CompiledJourney {
    string id
    string name
    string version
    string type
    string description
    string entry_step_id
    string steps_by_id
    string edges
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  Edge {
    string source
    string target
    string condition
    string label
  }
  CompiledJourney }o--|| JourneyStep : steps_by_id
  CompiledJourney ||--o{ Edge : edges
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | no | — | — | — |
| `name` | `str` | no | — | — | — |
| `version` | `str` | no | — | — | — |
| `type` | `str` | no | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `entry_step_id` | `Optional[str]` | yes | — | — | — |
| `steps_by_id` | `Dict[str, JourneyStep]` | yes | — | — | [JourneyStep](journeystep.md) (many → 1) |
| `edges` | `List[Edge]` | yes | — | — | [Edge](edge.md) (1 → many) |
| `metadata` | `Optional[Dict[str, Any]]` | yes | — | — | — |

## Outbound relations

- `steps_by_id` → [JourneyStep](journeystep.md) (many → 1) — `spikes/HUB-003/compiler/models.py`
- `edges` → [Edge](edge.md) (1 → many) — `spikes/HUB-003/compiler/models.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
