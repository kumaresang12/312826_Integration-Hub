# Sequence flow — `GET` `/v1/a2a/agents`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents`_

9 rendered call-graph hop(s) from `discover_agents` (flow has 24 raw step(s) at depths up to 3; 12 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50.

**Participants:** Client → API → Service → Service: Agents → Domain → Service: AgentCard

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant Service as Service
    participant Service_Agents as Service: Agents
    participant Domain as Domain
    participant Service_AgentCard as Service: AgentCard

    Client->>API: GET /v1/a2a/agents
    Service->>Service_Agents: Agents() (?)
    Service->>Domain: AgentDiscoveryQuery()
    Service->>Service_AgentCard: AgentCardService()
    Service_AgentCard->>Service: get_agent_registry_service()
    Service_AgentCard->>Domain: SupportedInterface()
    Service_AgentCard->>Domain: SupportedInterface()
    Service_AgentCard->>Domain: A2AAgentProvider()
    Service_AgentCard->>Domain: A2AAgentCapabilities()
    Service_AgentCard->>Domain: A2AAgentCapabilities()
    API-->>Client: response

    %% confidence per step: [0.5, 1.0, 0.85, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:356` |
| 2 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Agents` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:359` |
| 3 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:362` |
| 4 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:363` |
| 5 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:364` |
| 6 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:365` |
| 7 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:366` |
| 8 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:367` |
| 9 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:368` |
| 10 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:376` |
| 11 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryQuery` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:383` |
| 12 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `split` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:385` |
| 13 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `split` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:386` |
| 14 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `split` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:387` |
| 15 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:392` |
| 16 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 17 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 18 | 2 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryQuery` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryQuery` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/models/a2a_protocol.py:431` |
| 19 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 20 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 21 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 22 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 23 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 24 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |

---

See also: [API reference](../../api-reference/routes/get__v1_a2a_agents.md) — request / response schema, parameters, and OpenAPI fragment.
