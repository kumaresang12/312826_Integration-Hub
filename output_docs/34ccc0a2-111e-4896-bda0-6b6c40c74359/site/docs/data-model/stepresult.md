# Entity — `StepResult`

_Source: `src/execution_service/executor/models.py:217` · Qualified name: `src/execution_service/executor/models.py::StepResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_StepResult plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ExecutionResult {
    string status
    string steps
    int total_duration_ms
    int steps_completed
    int steps_failed
    int steps_skipped
    string error
    string metadata
  }
  StepContext {
    string step
    string agent
    string tenant_id
    string execution_id
    string previous_results
    string caller_token
    string metadata
  }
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
  ExecutionResult ||--o{ StepResult : steps
  StepContext ||--o{ StepResult : previous_results
  StepEvent }o--|| StepResult : result
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `step_id` | `str` | yes | — | — | — |
| `status` | `ExecutionStatus` | yes | — | — | — |
| `output` | `str | None` | yes | — | — | — |
| `error` | `str | None` | yes | — | — | — |
| `output_data` | `dict[str, Any]` | yes | — | — | — |
| `duration_ms` | `int` | yes | — | — | — |
| `agent_used` | `str | None` | yes | — | — | — |
| `metadata` | `dict[str, Any]` | yes | — | — | — |
| `verbose` | `dict[str, Any] | None` | yes | — | — | — |
| `started_at` | `datetime | None` | yes | — | — | — |
| `completed_at` | `datetime | None` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [ExecutionResult](executionresult.md) via `steps` (1 → many) — `src/execution_service/executor/models.py`
- [StepContext](stepcontext.md) via `previous_results` (1 → many) — `src/execution_service/executor/models.py`
- [StepEvent](stepevent.md) via `result` (many → 1) — `src/execution_service/executor/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
