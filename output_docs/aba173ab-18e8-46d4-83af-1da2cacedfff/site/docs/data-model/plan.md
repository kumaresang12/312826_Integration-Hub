# Entity — `Plan`

_Source: `spikes/HUB-001/backend/app/schemas/plan_schema.py:48` · Qualified name: `spikes/HUB-001/backend/app/schemas/plan_schema.py::Plan` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_Plan plus 4 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  Plan {
    string name
    string description
    string steps
    string metadata
    string journey_id
  }
  Step {
    string id
    string name
    string description
    string action
    string config
  }
  PlanMetadata {
    string version
    string author
    string created
    string schema_version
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
  Plan ||--o{ Step : steps
  Plan }o--|| PlanMetadata : metadata
  Workflow }o--|| Plan : plan
  WorkflowResponse }o--|| Plan : plan
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `name` | `str` | yes | — | — | — |
| `description` | `str` | yes | — | — | — |
| `steps` | `List[Step]` | yes | — | — | [Step](step.md) (1 → many) |
| `metadata` | `PlanMetadata` | yes | — | — | [PlanMetadata](planmetadata.md) (many → 1) |
| `journey_id` | `Optional[str]` | yes | — | — | — |

## Outbound relations

- `steps` → [Step](step.md) (1 → many) — `spikes/HUB-001/backend/app/schemas/plan_schema.py`
- `metadata` → [PlanMetadata](planmetadata.md) (many → 1) — `spikes/HUB-001/backend/app/schemas/plan_schema.py`

## Inbound relations

- [Workflow](workflow.md) via `plan` (many → 1) — `src/reinvention_ai_integration_hub/models/planning.py`
- [WorkflowResponse](workflowresponse.md) via `plan` (many → 1) — `src/reinvention_ai_integration_hub/models/planning.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
