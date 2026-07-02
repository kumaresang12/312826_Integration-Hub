# Entity — `NormalizedStep`

_Source: `src/execution_service/executor/models.py:64` · Qualified name: `src/execution_service/executor/models.py::NormalizedStep` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_NormalizedStep plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  NormalizedPlan {
    string steps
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
  NormalizedPlan ||--o{ NormalizedStep : steps
  StepContext }o--|| NormalizedStep : step
  StepEvent }o--|| NormalizedStep : step
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `step_id` | `str` | yes | — | — | — |
| `step_number` | `str` | yes | — | — | — |
| `name` | `str` | yes | — | — | — |
| `description` | `str | None` | yes | — | — | — |
| `matched_agent_id` | `str | None` | yes | — | — | — |
| `matched_agent_name` | `str | None` | yes | — | — | — |
| `matched_agent_provider` | `str | None` | yes | — | — | — |
| `justification` | `str | None` | yes | — | — | — |
| `phase` | `str | None` | yes | — | — | — |
| `phase_description` | `str | None` | yes | — | — | — |
| `sub_phase` | `str | None` | yes | — | — | — |
| `sub_phase_description` | `str | None` | yes | — | — | — |
| `depends_on` | `list[str]` | yes | — | — | — |
| `is_parallelizable` | `bool` | yes | — | — | — |
| `tool_metadata` | `dict[str, Any]` | yes | — | — | — |
| `agent_metadata` | `dict[str, Any]` | yes | — | — | — |
| `execution_mode` | `str | None` | yes | — | — | — |
| `mcp_tool_name` | `str | None` | yes | — | — | — |
| `tool_chain` | `list[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [NormalizedPlan](normalizedplan.md) via `steps` (1 → many) — `src/execution_service/executor/models.py`
- [StepContext](stepcontext.md) via `step` (many → 1) — `src/execution_service/executor/models.py`
- [StepEvent](stepevent.md) via `step` (many → 1) — `src/execution_service/executor/models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
