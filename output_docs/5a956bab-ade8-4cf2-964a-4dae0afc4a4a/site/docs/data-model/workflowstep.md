# Entity — `WorkflowStep`

_Source: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:31` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::WorkflowStep` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_WorkflowStep plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  WorkflowStep {
    string phase
    string phase_description
    string sub_phase
    string sub_phase_description
    string step_number
    string name
    string description
    string prerequisites
  }
  StepAgentMatch {
    string step
    string agent
    string agent_match
    string ranked_agents
    string skills
    string justification
  }
  StepAgentMatch }o--|| WorkflowStep : step
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `phase` | `str` | no | — | — | — |
| `phase_description` | `Optional[str]` | yes | — | — | — |
| `sub_phase` | `str` | no | — | — | — |
| `sub_phase_description` | `Optional[str]` | yes | — | — | — |
| `step_number` | `str` | no | — | — | — |
| `name` | `str` | no | — | — | — |
| `description` | `str` | no | — | — | — |
| `prerequisites` | `Optional[str]` | yes | — | — | — |
| `depends_on` | `Optional[List[str]]` | yes | — | — | — |
| `is_parallelizable` | `bool` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [StepAgentMatch](stepagentmatch.md) via `step` (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
