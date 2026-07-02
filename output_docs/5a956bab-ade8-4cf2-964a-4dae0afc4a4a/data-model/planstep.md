# Entity — `PlanStep`

_Source: `src/reinvention_ai_integration_hub/models/planning.py:64` · Qualified name: `src/reinvention_ai_integration_hub/models/planning.py::PlanStep` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_PlanStep plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ValidationResult {
    string severity
    string code
    string message
    string step_id
  }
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
  PlanStep ||--o{ ValidationResult : validation_results
  PlanPhase ||--o{ PlanStep : steps
  PlanSubPhase ||--o{ PlanStep : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `step_number` | `str | None` | yes | — | — | — |
| `step_name` | `str` | no | — | — | — |
| `step_description` | `str | None` | yes | — | — | — |
| `tool_id` | `str | None` | yes | — | — | — |
| `connector_id` | `str | None` | yes | — | — | — |
| `depends_on` | `list[str]` | yes | — | — | — |
| `inputs` | `dict[str, Any]` | yes | — | — | — |
| `outputs` | `dict[str, Any]` | yes | — | — | — |
| `is_parallelizable` | `bool` | yes | — | — | — |
| `validation_results` | `list[ValidationResult]` | yes | — | — | [ValidationResult](validationresult.md) (1 → many) |

## Outbound relations

- `validation_results` → [ValidationResult](validationresult.md) (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

## Inbound relations

- [PlanPhase](planphase.md) via `steps` (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`
- [PlanSubPhase](plansubphase.md) via `steps` (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
