# Entity — `WorkflowResponse`

_Source: `src/reinvention_ai_integration_hub/models/planning.py:155` · Qualified name: `src/reinvention_ai_integration_hub/models/planning.py::WorkflowResponse` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_WorkflowResponse plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  WorkflowResponse {
    string workflow_id
    string state
    string plan
    string message
  }
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  WorkflowResponse }o--|| Plan : plan
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `workflow_id` | `str` | no | — | — | — |
| `state` | `WorkflowState` | no | — | — | — |
| `plan` | `Plan | None` | yes | — | — | [Plan](plan.md) (many → 1) |
| `message` | `str | None` | yes | — | — | — |

## Outbound relations

- `plan` → [Plan](plan.md) (many → 1) — `src/reinvention_ai_integration_hub/models/planning.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
