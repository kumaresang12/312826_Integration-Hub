# Entity — `SkillMatchResult`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:443` · Qualified name: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_SkillMatchResult plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  SkillMatchResult {
    string agent
    string matchedSkills
    string matchScore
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
  SkillMatchResult }o--|| A2AAgentCard : agent
  SkillMatchResult ||--o{ A2AAgentSkill : matchedSkills
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agent` | `A2AAgentCard` | no | — | — | [A2AAgentCard](a2aagentcard.md) (many → 1) |
| `matchedSkills` | `List[A2AAgentSkill]` | no | — | — | [A2AAgentSkill](a2aagentskill.md) (1 → many) |
| `matchScore` | `float  # 0.0 to 1.0` | no | — | — | — |

## Outbound relations

- `agent` → [A2AAgentCard](a2aagentcard.md) (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py`
- `matchedSkills` → [A2AAgentSkill](a2aagentskill.md) (1 → many) — `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py`

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `POST` | [/v1/a2a/match/skills](../api-reference/routes/post__v1_a2a_match_skills.md) | response 200 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
