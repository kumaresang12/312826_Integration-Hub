# Entity — `StepContext`

_Source: `src/execution_service/executor/models.py:437` · Qualified name: `src/execution_service/executor/models.py::StepContext` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_StepContext plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  StepContext {
    string step
    string agent
    string tenant_id
    string execution_id
    string previous_results
    string caller_token
    string metadata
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
  ResolvedAgent {
    string agent_id
    string agent_name
    string agent_type
    string provider
    string url
    string agent_card
    string runtime
    string marketplace_info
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
  StepContext }o--|| NormalizedStep : step
  StepContext }o--|| ResolvedAgent : agent
  StepContext ||--o{ StepResult : previous_results
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `step` | `NormalizedStep` | yes | — | — | [NormalizedStep](normalizedstep.md) (many → 1) |
| `agent` | `ResolvedAgent` | yes | — | — | [ResolvedAgent](resolvedagent.md) (many → 1) |
| `tenant_id` | `str` | yes | — | — | — |
| `execution_id` | `str` | yes | — | — | — |
| `previous_results` | `list[StepResult]` | yes | — | — | [StepResult](stepresult.md) (1 → many) |
| `caller_token` | `str | None` | yes | — | — | — |
| `metadata` | `dict[str, Any]` | yes | — | — | — |

## Outbound relations

- `step` → [NormalizedStep](normalizedstep.md) (many → 1) — `src/execution_service/executor/models.py`
- `agent` → [ResolvedAgent](resolvedagent.md) (many → 1) — `src/execution_service/executor/models.py`
- `previous_results` → [StepResult](stepresult.md) (1 → many) — `src/execution_service/executor/models.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
