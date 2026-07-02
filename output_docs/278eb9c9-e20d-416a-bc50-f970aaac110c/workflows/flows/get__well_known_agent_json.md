# Sequence flow — `GET` `/.well-known/agent.json`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card`_

13 rendered call-graph hop(s) from `get_well_known_agent_card` (flow has 24 raw step(s) at depths up to 3; 8 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.50. Diagram truncated from 16 renderable steps.

**Participants:** Client → API → Service → Service: Card → Service: AgentCard → fn: get_agent_by_id → Domain → fn: get_all_agents

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant Service as Service
    participant Service_Card as Service: Card
    participant Service_AgentCard as Service: AgentCard
    participant fn_get_agent_by_id as fn: get_agent_by_id
    participant Domain as Domain
    participant fn_get_all_agents as fn: get_all_agents

    Client->>API: GET /.well-known/agent.json
    Service->>Service_Card: Card() (?)
    Service->>Service_AgentCard: AgentCardService()
    Service_AgentCard->>fn_get_agent_by_id: get_agent_by_id()
    Service_AgentCard->>Service: get_agent_registry_service()
    Service_AgentCard->>Domain: SupportedInterface()
    Service_AgentCard->>Domain: SupportedInterface()
    Service_AgentCard->>Domain: A2AAgentProvider()
    Service_AgentCard->>Domain: A2AAgentCapabilities()
    Service_AgentCard->>Domain: A2AAgentCapabilities()
    Service_AgentCard->>Domain: A2AAgentSkill()
    Service_AgentCard->>Domain: A2AAgentCard()
    Service_AgentCard->>fn_get_agent_by_id: get_agent_by_id()
    Service_AgentCard->>fn_get_all_agents: get_all_agents()
    API-->>Client: response

    %% confidence per step: [0.5, 0.85, 0.85, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]
    %% truncated to 16 rendered steps (flow has 24 raw)
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:296` |
| 2 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `Card` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:299` |
| 3 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:302` |
| 4 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `Query` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:303` |
| 5 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:313` |
| 6 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `get_agent_card` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:314` |
| 7 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_well_known_agent_card` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:317` |
| 8 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 9 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 10 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 11 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 12 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 13 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 14 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 15 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 16 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |
| 17 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentSkill` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:109` |
| 18 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCard` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:135` |
| 19 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_agent_by_id` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 20 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_all_agents` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 21 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:200` |
| 22 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:214` |
| 23 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:217` |
| 24 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryResult` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:272` |

---

See also: [API reference](../../api-reference/routes/get__well_known_agent_json.md) — request / response schema, parameters, and OpenAPI fragment.
