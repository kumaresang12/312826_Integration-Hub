# Entity — `StepAgentMatch`

_Source: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:107` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::StepAgentMatch` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_StepAgentMatch plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  StepAgentMatch {
    string step
    string agent
    string agent_match
    string ranked_agents
    string skills
    string justification
  }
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
  RankedAgent {
    string agent
    string agent_match
    float score
  }
  HybridAgentMatcherResult {
    string matches
    string raw_llm_response
    string inferred_skills_map
  }
  StepAgentMatch }o--|| WorkflowStep : step
  StepAgentMatch ||--o{ RankedAgent : ranked_agents
  HybridAgentMatcherResult ||--o{ StepAgentMatch : matches
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `step` | `WorkflowStep` | no | — | — | [WorkflowStep](workflowstep.md) (many → 1) |
| `agent` | `Optional[Any]  # Primary matched agent (highest score), AgentRegistry type` | yes | — | — | — |
| `agent_match` | `Optional[Any]  # Match details for primary agent, AgentMatch type` | yes | — | — | — |
| `ranked_agents` | `List[RankedAgent]` | yes | — | — | [RankedAgent](rankedagent.md) (1 → many) |
| `skills` | `List[str]` | yes | — | — | — |
| `justification` | `str` | yes | — | — | — |

## Outbound relations

- `step` → [WorkflowStep](workflowstep.md) (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py`
- `ranked_agents` → [RankedAgent](rankedagent.md) (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py`

## Inbound relations

- [HybridAgentMatcherResult](hybridagentmatcherresult.md) via `matches` (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
