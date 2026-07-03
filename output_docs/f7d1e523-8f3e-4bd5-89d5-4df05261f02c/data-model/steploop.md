# Entity — `StepLoop`

_Source: `spikes/HUB-003/compiler/models.py:21` · Qualified name: `spikes/HUB-003/compiler/models.py::StepLoop` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_StepLoop plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  StepLoop {
    string mode
    string condition
    string collection
    int maxIterations
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  JourneyStep }o--|| StepLoop : loop
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `mode` | `Literal["while", "forEach"]` | yes | — | — | — |
| `condition` | `Optional[str]` | yes | — | — | — |
| `collection` | `Optional[str]` | yes | — | — | — |
| `maxIterations` | `int` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [JourneyStep](journeystep.md) via `loop` (many → 1) — `spikes/HUB-003/compiler/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
