# Entity — `A2AAgentCard`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:204` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCard` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_A2AAgentCard plus 10 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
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
  SupportedInterface {
    string url
    string protocolBinding
    string protocolVersion
  }
  A2AAgentProvider {
    string organization
    string url
  }
  A2AAgentCapabilities {
    boolean streaming
    boolean pushNotifications
    boolean stateTransitionHistory
    boolean extendedAgentCard
    string extensions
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
  SecurityScheme {
    string type
    string description
    string name
    string in_
    string scheme
    string bearer_format
    string flows
    string openid_connect_url
  }
  AgentCardSignature {
    string algorithm
    string keyId
    string signature
  }
  AgentDiscoveryResult {
    string agents
    int total
    string query
  }
  AgentMatch {
    string agent_card
    string match_score
    string matched_skills
    string justification
    string score_breakdown
  }
  A2AAgentCard ||--o{ SupportedInterface : supportedInterfaces
  A2AAgentCard }o--|| A2AAgentProvider : provider
  A2AAgentCard }o--|| A2AAgentCapabilities : capabilities
  A2AAgentCard ||--o{ A2AAgentSkill : skills
  A2AAgentCard }o--|| SecurityScheme : securitySchemes
  A2AAgentCard ||--o{ AgentCardSignature : signatures
  AgentDiscoveryResult ||--o{ A2AAgentCard : agents
  AgentMatch }o--|| A2AAgentCard : agent_card
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `name` | `str` | yes | — | — | — |
| `description` | `str` | yes | — | — | — |
| `agentId` | `Optional[str]` | yes | — | — | — |
| `version` | `str` | yes | — | — | — |
| `supportedInterfaces` | `List[SupportedInterface]` | yes | — | — | [SupportedInterface](supportedinterface.md) (1 → many) |
| `url` | `Optional[str]` | yes | — | — | — |
| `provider` | `Optional[A2AAgentProvider]` | yes | — | — | [A2AAgentProvider](a2aagentprovider.md) (many → 1) |
| `capabilities` | `A2AAgentCapabilities` | yes | — | — | [A2AAgentCapabilities](a2aagentcapabilities.md) (many → 1) |
| `skills` | `List[A2AAgentSkill]` | yes | — | — | [A2AAgentSkill](a2aagentskill.md) (1 → many) |
| `securitySchemes` | `Dict[str, SecurityScheme]` | yes | — | — | [SecurityScheme](securityscheme.md) (many → 1) |
| `security` | `List[Dict[str, List[str]]]` | yes | — | — | — |
| `defaultInputModes` | `List[str]` | yes | — | — | — |
| `defaultOutputModes` | `List[str]` | yes | — | — | — |
| `iconUrl` | `Optional[str]` | yes | — | — | — |
| `documentationUrl` | `Optional[str]` | yes | — | — | — |
| `signatures` | `List[AgentCardSignature]` | yes | — | — | [AgentCardSignature](agentcardsignature.md) (1 → many) |
| `createdAt` | `Optional[datetime]` | yes | — | — | — |
| `updatedAt` | `Optional[datetime]` | yes | — | — | — |

## Outbound relations

- `supportedInterfaces` → [SupportedInterface](supportedinterface.md) (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- `provider` → [A2AAgentProvider](a2aagentprovider.md) (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- `capabilities` → [A2AAgentCapabilities](a2aagentcapabilities.md) (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- `skills` → [A2AAgentSkill](a2aagentskill.md) (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- `securitySchemes` → [SecurityScheme](securityscheme.md) (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- `signatures` → [AgentCardSignature](agentcardsignature.md) (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

## Inbound relations

- [AgentDiscoveryResult](agentdiscoveryresult.md) via `agents` (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- [AgentMatch](agentmatch.md) via `agent_card` (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- [DelegatedTask](delegatedtask.md) via `agent_card` (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py`
- [SkillMatchResult](skillmatchresult.md) via `agent` (many → 1) — `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py`

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/.well-known/agent-card.json](../api-reference/routes/get__well_known_agent_card_json.md) | response 200 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:325` |
| `GET` | [/.well-known/agent.json](../api-reference/routes/get__well_known_agent_json.md) | response 200 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |
| `GET` | [/v1/a2a/agents/{agent_id}](../api-reference/routes/get__v1_a2a_agents_agent_id.md) | response 200 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
