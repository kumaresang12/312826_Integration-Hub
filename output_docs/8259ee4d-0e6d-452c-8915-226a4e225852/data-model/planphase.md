# Entity — `PlanPhase`

_Source: `src/reinvention_ai_integration_hub/models/planning.py:88` · Qualified name: `src/reinvention_ai_integration_hub/models/planning.py::PlanPhase` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_PlanPhase plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  PlanPhase {
    string phase_name
    string phase_description
    string sub_phases
    string steps
  }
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
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  PlanPhase ||--o{ PlanSubPhase : sub_phases
  PlanPhase ||--o{ PlanStep : steps
  Plan ||--o{ PlanPhase : phases
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `phase_name` | `str  # e.g. "Phase 1: Discovery & Assessment"` | no | — | — | — |
| `phase_description` | `str | None` | yes | — | — | — |
| `sub_phases` | `list[PlanSubPhase]` | yes | — | — | [PlanSubPhase](plansubphase.md) (1 → many) |
| `steps` | `list[PlanStep]` | yes | — | — | [PlanStep](planstep.md) (1 → many) |

## Outbound relations

- `sub_phases` → [PlanSubPhase](plansubphase.md) (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`
- `steps` → [PlanStep](planstep.md) (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

## Inbound relations

- [Plan](plan.md) via `phases` (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
