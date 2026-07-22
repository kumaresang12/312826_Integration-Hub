# Entity — `ExecutionResult`

_Source: `src/execution_service/executor/models.py:410` · Qualified name: `src/execution_service/executor/models.py::ExecutionResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_ExecutionResult plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  ExecutionResult ||--o{ StepResult : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `status` | `ExecutionStatus` | yes | — | — | — |
| `steps` | `list[StepResult]` | yes | — | — | [StepResult](stepresult.md) (1 → many) |
| `total_duration_ms` | `int` | yes | — | — | — |
| `steps_completed` | `int` | yes | — | — | — |
| `steps_failed` | `int` | yes | — | — | — |
| `steps_skipped` | `int` | yes | — | — | — |
| `error` | `str | None` | yes | — | — | — |
| `metadata` | `dict[str, Any]` | yes | — | — | — |
| `started_at` | `datetime | None` | yes | — | — | — |
| `completed_at` | `datetime | None` | yes | — | — | — |

## Outbound relations

- `steps` → [StepResult](stepresult.md) (1 → many) — `src/execution_service/executor/models.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
