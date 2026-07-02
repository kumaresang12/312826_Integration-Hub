# Entity — `StepEvent`

_Source: `src/execution_service/executor/models.py:237` · Qualified name: `src/execution_service/executor/models.py::StepEvent` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_StepEvent plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  StepEvent {
    string type
    string step
    string result
    date timestamp
    string message
    string execution_summary
    string total_steps
    string workflow_id
  }
  NormalizedStep {
    string step_id
    string step_number
    string name
    string description
    string matched_agent_id
    string matched_agent_name
    string matched_agent_provider
    string justification
  }
  StepResult {
    string step_id
    string status
    string output
    string error
    string output_data
    int duration_ms
    string agent_used
    string metadata
  }
  StepEvent }o--|| NormalizedStep : step
  StepEvent }o--|| StepResult : result
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `type` | `StepEventType` | yes | — | — | — |
| `step` | `NormalizedStep | None` | yes | — | — | [NormalizedStep](normalizedstep.md) (many → 1) |
| `result` | `StepResult | None` | yes | — | — | [StepResult](stepresult.md) (many → 1) |
| `timestamp` | `datetime` | yes | — | — | — |
| `message` | `str | None` | yes | — | — | — |
| `execution_summary` | `dict[str, Any] | None` | yes | — | — | — |
| `total_steps` | `int | None` | yes | — | — | — |
| `workflow_id` | `str | None` | yes | — | — | — |
| `hitl_context` | `dict[str, Any] | None` | yes | — | — | — |

## Outbound relations

- `step` → [NormalizedStep](normalizedstep.md) (many → 1) — `src/execution_service/executor/models.py`
- `result` → [StepResult](stepresult.md) (many → 1) — `src/execution_service/executor/models.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
