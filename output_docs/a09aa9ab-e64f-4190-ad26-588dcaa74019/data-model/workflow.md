# Entity — `Workflow`

_Source: `src/reinvention_ai_integration_hub/models/planning.py:120` · Qualified name: `src/reinvention_ai_integration_hub/models/planning.py::Workflow` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_Workflow plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  Workflow }o--|| Plan : plan
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `tenant_id` | `str` | no | — | — | — |
| `goal` | `str  # The user's original natural-language goal` | no | — | — | — |
| `state` | `WorkflowState` | yes | — | — | — |
| `plan` | `Plan | None` | yes | — | — | [Plan](plan.md) (many → 1) |
| `pending_questions_xml` | `str | None` | yes | — | — | — |
| `clarification_answers` | `str | None` | yes | — | — | — |
| `tool_call_log` | `list[dict[str, Any]]` | yes | — | — | — |
| `retry_count` | `int` | yes | — | — | — |
| `clarification_round` | `int` | yes | — | — | — |
| `execution_payload` | `dict[str, Any] | None` | yes | — | — | — |
| `created_at` | `datetime` | yes | — | — | — |
| `updated_at` | `datetime` | yes | — | — | — |

## Outbound relations

- `plan` → [Plan](plan.md) (many → 1) — `src/reinvention_ai_integration_hub/models/planning.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
