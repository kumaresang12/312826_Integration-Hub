# Entity — `AgentMatch`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py:120` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py::AgentMatch` · Persistence: transient (🧱)_

**Annotations:** `dataclass`

## Focused diagram

_AgentMatch plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  AgentMatch {
    string agent_card
    string match_score
    string matched_skills
    string justification
    string score_breakdown
  }
  A2AAgentCard {
    string name
    string description
    string agentId
    string version
    string supportedInterfaces
    string url
    string provider
    string capabilities
  }
  A2AAgentSkill {
    string id
    string name
    string description
    string tags
    string examples
    string inputModes
    string outputModes
  }
  AgentMatch }o--|| A2AAgentCard : agent_card
  AgentMatch ||--o{ A2AAgentSkill : matched_skills
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agent_card` | `A2AAgentCard` | no | — | — | [A2AAgentCard](a2aagentcard.md) (many → 1) |
| `match_score` | `float  # 0.0 to 1.0` | no | — | — | — |
| `matched_skills` | `List[A2AAgentSkill]` | no | — | — | [A2AAgentSkill](a2aagentskill.md) (1 → many) |
| `justification` | `str` | no | — | — | — |
| `score_breakdown` | `Dict[str, float]` | yes | — | — | — |

## Outbound relations

- `agent_card` → [A2AAgentCard](a2aagentcard.md) (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- `matched_skills` → [A2AAgentSkill](a2aagentskill.md) (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`

## Inbound relations

_No other entity in this codebase references this entity._

---

See also: [Data model index](index.md) — full ER diagram and entities table.
