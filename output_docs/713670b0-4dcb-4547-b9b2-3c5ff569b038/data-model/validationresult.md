# Entity — `ValidationResult`

_Source: `src/reinvention_ai_integration_hub/models/planning.py:55` · Qualified name: `src/reinvention_ai_integration_hub/models/planning.py::ValidationResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ValidationResult plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  ValidationResult {
    string severity
    string code
    string message
    string step_id
  }
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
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
  Plan ||--o{ ValidationResult : validation_results
  PlanStep ||--o{ ValidationResult : validation_results
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `severity` | `ValidationSeverity` | no | — | — | — |
| `code` | `str  # Machine-readable e.g. "REGISTRY_MISS", "DAG_CYCLE"` | no | — | — | — |
| `message` | `str  # Human-readable explanation` | no | — | — | — |
| `step_id` | `str | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [Plan](plan.md) via `validation_results` (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`
- [PlanStep](planstep.md) via `validation_results` (1 → many) — `src/reinvention_ai_integration_hub/models/planning.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
