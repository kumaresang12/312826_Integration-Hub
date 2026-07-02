# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a`

_Domain hint: `Agent-to-Agent (A2A) protocol integration and agent discovery/matching within an AI agent orchestration hub`_

## Responsibility

Implements the Agent-to-Agent (A2A) protocol integration layer for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` exposing FastAPI endpoints for publishing Agent Cards and matching agents by skills, (2) an `A2AClientAgent` for delegating tasks to and executing work on remote agents following the A2A protocol, and (3) an `A2ASDKAdapter` that bidirectionally converts between the project's internal `a2a_protocol` models and the official `a2a-sdk` types. Together these enable both inbound agent discovery and outbound task delegation over A2A while preserving compatibility with existing internal models. The graph reports this module as isolated, so no other modules in the tracked graph currently import from or into it.

## Public surface

- `A2AClientAgent`
- `get_a2a_client_agent`
- `TaskRequirements`
- `TaskPriority`
- `AgentMatch`
- `DelegatedTask`
- `A2AClientAgentError`
- `TaskDelegationError`
- `A2ASDKAdapter`
- `get_sdk_adapter`
- `AgentCardService`
- `get_agent_card_service`
- `get_well_known_agent_card`
- `get_agent_card_litellm`
- `discover_agents`
- `get_agent_card_by_id`
- `get_agent_skills`
- `match_agents_by_skills`
- `SkillMatchRequest`
- `SkillMatchResult`

## Collaborators

- `models.a2a_protocol`
- `models.agent_registry`
- `services.agent_registry_service`
- `a2a.client (a2a-sdk)`
- `a2a.types (a2a-sdk)`
- `fastapi`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the a2a (agent-to-agent) module within the agent… | — |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements an A2A (Agent-to-Agent) protocol client that handles task delegation, agent discovery,… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | Provides bidirectional conversion between custom A2A protocol types and official a2a-sdk types, e… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements A2A (Agent-to-Agent) protocol discovery services for finding and serving age… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.
