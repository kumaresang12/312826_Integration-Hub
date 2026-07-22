# Sequence flow — `POST` `/v1/a2a/match/skills`

_Source: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills`_

9 rendered call-graph hop(s) from `match_agents_by_skills` (flow has 24 raw step(s) at depths up to 3; 10 filtered as decorators, builtins, helpers, or self-edges). Weakest step confidence 0.70.

**Participants:** Client → API → Service → Service: SkillMatchResult → Service: AgentCard → fn: get_all_agents → Domain

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant API as API
    participant Service as Service
    participant Service_SkillMatchResult as Service: SkillMatchResult
    participant Service_AgentCard as Service: AgentCard
    participant fn_get_all_agents as fn: get_all_agents
    participant Domain as Domain

    Client->>API: POST /v1/a2a/match/skills
    Service->>Service_SkillMatchResult: SkillMatchResult()
    Service->>Service_AgentCard: AgentCardService()
    Service_AgentCard->>fn_get_all_agents: get_all_agents()
    Service_AgentCard->>Service: get_agent_registry_service()
    Service_AgentCard->>Domain: SupportedInterface()
    Service_AgentCard->>Domain: SupportedInterface()
    Service_AgentCard->>Domain: A2AAgentProvider()
    Service_AgentCard->>Domain: A2AAgentCapabilities()
    Service_AgentCard->>Domain: A2AAgentCapabilities()
    API-->>Client: response

    %% confidence per step: [1.0, 0.85, 0.85, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7]
```

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `post` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:450` |
| 2 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:456` |
| 3 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:463` |
| 4 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `get_all_agent_cards` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:464` |
| 5 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:473` |
| 6 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:473` |
| 7 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:474` |
| 8 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `lower` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:474` |
| 9 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `any` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:480` |
| 10 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `any` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:486` |
| 11 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `append` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:492` |
| 12 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `append` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:503` |
| 13 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchResult` | `src` | yes | 1.00 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:503` |
| 14 | 1 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::match_agents_by_skills` | `sort` | `src` | no | 0.50 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:510` |
| 15 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:283` |
| 16 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::get_agent_card_service` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:287` |
| 17 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService.get_all_agent_cards` | `tests/agent_registry_app.py::get_all_agents` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:181` |
| 18 | 2 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchResult` | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::SkillMatchResult` | `src` | yes | 0.85 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:443` |
| 19 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/services/agent_registry_service.py::get_agent_registry_service` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:50` |
| 20 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:67` |
| 21 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::SupportedInterface` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:73` |
| 22 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentProvider` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:90` |
| 23 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:95` |
| 24 | 3 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py::AgentCardService` | `src/reinvention_ai_integration_hub/models/a2a_protocol.py::A2AAgentCapabilities` | `src` | yes | 0.70 | `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py:98` |

---

See also: [API reference](../../api-reference/routes/post__v1_a2a_match_skills.md) — request / response schema, parameters, and OpenAPI fragment.
