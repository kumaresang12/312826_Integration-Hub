# Entity — `A2AAgentSkill`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:99` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentSkill` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_A2AAgentSkill plus 3 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  A2AAgentSkill {
    string id
    string name
    string description
    string tags
    string examples
    string inputModes
    string outputModes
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
  AgentMatch {
    string agent_card
    string match_score
    string matched_skills
    string justification
    string score_breakdown
  }
  SkillMatchResult {
    string agent
    string matchedSkills
    string matchScore
  }
  A2AAgentCard ||--o{ A2AAgentSkill : skills
  AgentMatch ||--o{ A2AAgentSkill : matched_skills
  SkillMatchResult ||--o{ A2AAgentSkill : matchedSkills
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `id` | `str` | yes | — | — | — |
| `name` | `str` | yes | — | — | — |
| `description` | `Optional[str]` | yes | — | — | — |
| `tags` | `List[str]` | yes | — | — | — |
| `examples` | `List[str]` | yes | — | — | — |
| `inputModes` | `List[str]` | yes | — | — | — |
| `outputModes` | `List[str]` | yes | — | — | — |

## Outbound relations

_No outbound relations._

## Inbound relations

- [A2AAgentCard](a2aagentcard.md) via `skills` (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- [AgentMatch](agentmatch.md) via `matched_skills` (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- [SkillMatchResult](skillmatchresult.md) via `matchedSkills` (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py`

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/v1/a2a/agents/{agent_id}/skills](../api-reference/routes/get__v1_a2a_agents_agent_id_skills.md) | response 200 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:415` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
