# Entity — `RankedAgent`

_Source: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py:98` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py::RankedAgent` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_RankedAgent plus 1 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  RankedAgent {
    string agent
    string agent_match
    float score
  }
  StepAgentMatch {
    string step
    string agent
    string agent_match
    string ranked_agents
    string skills
    string justification
  }
  StepAgentMatch ||--o{ RankedAgent : ranked_agents
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agent` | `Any  # AgentRegistry type` | no | — | — | — |
| `agent_match` | `Any  # AgentMatch type` | no | — | — | — |
| `score` | `float` | no | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [StepAgentMatch](stepagentmatch.md) via `ranked_agents` (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py`

---

See also: [Data model index](index.md) — full ER diagram and entities table.
