# Entity — `AgentDiscoveryResult`

_Source: `src/reinvention_ai_integration_hub/models/a2a_protocol.py:444` · Qualified name: `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryResult` · Persistence: transient (🧱)_

**Annotations:** `pydantic.BaseModel`

## Focused diagram

_AgentDiscoveryResult plus 2 1-hop neighbour(s). Edge direction follows the relation cardinality detected by the diagram-agent._

```mermaid
erDiagram
  AgentDiscoveryResult {
    string agents
    int total
    string query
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
  AgentDiscoveryQuery {
    string skill
    string tags
    string inputModes
    string outputModes
    string capabilities
    string provider
  }
  AgentDiscoveryResult ||--o{ A2AAgentCard : agents
  AgentDiscoveryResult }o--|| AgentDiscoveryQuery : query
```

## Fields

| Name | Type | Optional | PK | FK | Relation |
|---|---|---|---|---|---|
| `agents` | `List[A2AAgentCard]` | yes | — | — | [A2AAgentCard](a2aagentcard.md) (1 → many) |
| `total` | `int` | yes | — | — | — |
| `query` | `Optional[AgentDiscoveryQuery]` | yes | — | — | [AgentDiscoveryQuery](agentdiscoveryquery.md) (many → 1) |

## Outbound relations

- `agents` → [A2AAgentCard](a2aagentcard.md) (1 → many) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`
- `query` → [AgentDiscoveryQuery](agentdiscoveryquery.md) (many → 1) — `src/reinvention_ai_integration_hub/models/a2a_protocol.py`

## Inbound relations

_No other entity in this codebase references this entity._

## Used by routes

API endpoints whose request or response schema references this entity (detected from `RouteDetail.request_body.ref_entity` / `RouteResponse.ref_entity`).

| Method | Path | Where | Source |
|---|---|---|---|
| `GET` | [/v1/a2a/agents](../api-reference/routes/get__v1_a2a_agents.md) | response 200 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |

---

See also: [Data model index](index.md) — full ER diagram and entities table.
