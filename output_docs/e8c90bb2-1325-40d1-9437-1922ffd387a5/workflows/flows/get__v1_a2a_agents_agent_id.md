# Sequence flow — `GET` `/v1/a2a/agents/{agent_id}`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id`_

13 rendered call-graph hop(s) from `get_agent_card_by_id` (flow has 24 raw step(s) at depths up to 3; 8 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.70. Diagram truncated from 16 renderable steps.

**Participants:** Client → API → Service → Service: AgentCard → fn: get_agent_by_id → Domain → fn: get_all_agents → fn: get_sdk_adapter

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant Service as Service
    participant Service_AgentCard as Service: AgentCard
    participant fn_get_agent_by_id as fn: get_agent_by_id
    participant Domain as Domain
    participant fn_get_all_agents as fn: get_all_agents
    participant fn_get_sdk_adapter as fn: get_sdk_adapter

    Client->>API: GET /v1/a2a/agents/{agent_id}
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
    Service_AgentCard->>fn_get_sdk_adapter: get_sdk_adapter()
    API-->>Client: response

    %% confidence per step: [0.85, 0.85, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]
    %% truncated to 16 rendered steps (flow has 24 raw)
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `get` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:395` |
| 2 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:401` |
| 3 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:403` |
| 4 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `get_agent_card` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:404` |
| 5 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_by_id` | `HTTPException` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:407` |
| 6 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 7 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 8 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_agent_card` | `tests/agent_registry_app.py::get_agent_by_id` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 9 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 10 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 11 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 12 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 13 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 14 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |
| 15 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentSkill` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:109` |
| 16 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCard` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:135` |
| 17 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_agent_by_id` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:171` |
| 18 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `tests/agent_registry_app.py::get_all_agents` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 19 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:200` |
| 20 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py::get_sdk_adapter` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:214` |
| 21 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::discover_agents` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:217` |
| 22 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::AgentDiscoveryResult` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:272` |
| 23 | 3 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.70 | `tests/agent_registry_app.py:163` |
| 24 | 3 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 0.70 | `tests/agent_registry_app.py:171` |

---

See also: [API reference](../../api-reference/routes/get__v1_a2a_agents_agent_id.md) — request / response schema, parameters, and OpenAPI fragment.
