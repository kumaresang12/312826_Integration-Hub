# Entity — `NormalizedPlan`

_Source: `src/execution_service/executor/models.py:129` · Qualified name: `src/execution_service/executor/models.py::NormalizedPlan` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_NormalizedPlan plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  NormalizedPlan {
    string steps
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
  NormalizedPlan ||--o{ NormalizedStep : steps
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `steps` | `list[NormalizedStep]` | yes | — | — | [NormalizedStep](normalizedstep.md) (1 → many) |
| `metadata` | `dict[str, Any]` | yes | — | — | — |

## Outbound relations

- `steps` → [NormalizedStep](normalizedstep.md) (1 → many) — `src/execution_service/executor/models.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
