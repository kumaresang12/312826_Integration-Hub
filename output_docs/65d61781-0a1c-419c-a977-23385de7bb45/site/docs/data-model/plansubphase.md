# Entity — `PlanSubPhase`

_Source: `src/reinvention_ai_integration_hub/models/planning.py:80` · Qualified name: `src/reinvention_ai_integration_hub/models/planning.py::PlanSubPhase` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_PlanSubPhase plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  PlanSubPhase {
    string sub_phase_name
    string sub_phase_description
    string steps
  }
  PlanStep {
    string id
    string step_number
    string step_name
    string step_description
    string tool_id
    string connector_id
    string depends_on
    string inputs
  }
  PlanPhase {
    string phase_name
    string phase_description
    string sub_phases
    string steps
  }
  PlanSubPhase ||--o{ PlanStep : steps
  PlanPhase ||--o{ PlanSubPhase : sub_phases
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `sub_phase_name` | `str  # e.g. "Blueprint", "Design", "Quality Engineering"` | no | — | — | — |
| `sub_phase_description` | `str | None` | yes | — | — | — |
| `steps` | `list[PlanStep]` | yes | — | — | [PlanStep](planstep.md) (1 → many) |

## Outbound relations

- `steps` → [PlanStep](planstep.md) (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

## Inbound relations

- [PlanPhase](planphase.md) via `sub_phases` (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
