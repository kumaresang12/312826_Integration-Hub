# Entity — `StepHuman`

_Source: `spikes/HUB-003/compiler/models.py:29` · Qualified name: `spikes/HUB-003/compiler/models.py::StepHuman` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_StepHuman plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  StepHuman {
    string role
    string approvalType
    string timeout
    string fallback
    string formSchema
  }
  JourneyStep {
    string id
    string name
    string description
    string action
    string config
  }
  JourneyStep }o--|| StepHuman : human
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `role` | `str` | yes | — | — | — |
| `approvalType` | `str` | yes | — | — | — |
| `timeout` | `Optional[str]` | yes | — | — | — |
| `fallback` | `Optional[str]` | yes | — | — | — |
| `formSchema` | `Optional[Dict[str, Any]]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [JourneyStep](journeystep.md) via `human` (many → 1) — `spikes/HUB-003/compiler/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
