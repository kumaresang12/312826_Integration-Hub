# Entity — `Plan`

_Source: `src/reinvention_ai_integration_hub/models/planning.py:97` · Qualified name: `src/reinvention_ai_integration_hub/models/planning.py::Plan` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_Plan plus 4 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  Plan {
    string id
    string rationale
    string phases
    string validation_results
    boolean has_hard_errors
    date created_at
  }
  PlanPhase {
    string phase_name
    string phase_description
    string sub_phases
    string steps
  }
  ValidationResult {
    string severity
    string code
    string message
    string step_id
  }
  Workflow {
    string id
    string tenant_id
    string goal
    string state
    string plan
    string pending_questions_xml
    string clarification_answers
    string tool_call_log
  }
  WorkflowResponse {
    string workflow_id
    string state
    string plan
    string message
  }
  Plan ||--o{ PlanPhase : phases
  Plan ||--o{ ValidationResult : validation_results
  Workflow }o--|| Plan : plan
  WorkflowResponse }o--|| Plan : plan
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `rationale` | `str` | no | — | — | — |
| `phases` | `list[PlanPhase]` | no | — | — | [PlanPhase](planphase.md) (1 → many) |
| `validation_results` | `list[ValidationResult]` | yes | — | — | [ValidationResult](validationresult.md) (1 → many) |
| `has_hard_errors` | `bool` | yes | — | — | — |
| `created_at` | `datetime` | yes | — | — | — |

## Outbound relations

- `phases` → [PlanPhase](planphase.md) (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`
- `validation_results` → [ValidationResult](validationresult.md) (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

## Inbound relations

- [Workflow](workflow.md) via `plan` (many → 1) — `src/reinvention_ai_integration_hub/models/planning.py`
- [WorkflowResponse](workflowresponse.md) via `plan` (many → 1) — `src/reinvention_ai_integration_hub/models/planning.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
