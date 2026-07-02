# Entity — `StepConditions`

_Source: `spikes/HUB-003/compiler/models.py:14` · Qualified name: `spikes/HUB-003/compiler/models.py::StepConditions` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_StepConditions plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  StepConditions {
    string on_success
    string on_failure
    string switch
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  JourneyStep }o--|| StepConditions : conditions
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `on_success` | `Optional[str]` | yes | — | — | — |
| `on_failure` | `Optional[str]` | yes | — | — | — |
| `switch` | `Optional[List[Dict[str, str]]]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [JourneyStep](journeystep.md) via `conditions` (many → 1) — `spikes/HUB-003/compiler/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
