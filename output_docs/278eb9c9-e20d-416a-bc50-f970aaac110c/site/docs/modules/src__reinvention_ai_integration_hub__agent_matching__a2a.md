# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a`

_Domain hint: `Agent-to-agent (A2A) protocol integration and inter-agent task delegation/discovery`_

## Responsibility

Implements the Agent-to-Agent (A2A) protocol layer for the agent_matching subsystem, providing agent discovery (via Agent Cards and skill-based matching), a client for delegating tasks to remote agents with lifecycle tracking, and an adapter that bridges the project's custom A2A protocol models with the official `a2a-sdk` types. Together these components enable both exposing local agents through standard A2A discovery endpoints and delegating work to remote A2A-compliant agents over HTTP or the SDK.

## Public surface

- `A2AClientAgent`
- `get_a2a_client_agent`
- `TaskPriority`
- `TaskRequirements`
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
- `SkillMatchRequest`
- `SkillMatchResult`
- `match_agents_by_skills`

## Collaborators

- `models.a2a_protocol`
- `models.agent_registry`
- `services.agent_registry_service`
- `a2a-sdk (a2a.client, a2a.types)`
- `fastapi`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the a2a (agent-to-agent) module within agent_matc… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements the A2A (Agent-to-Agent) protocol client for delegating tasks to remote agents. Manage… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter layer that bidirectionally converts between custom A2A protocol typ… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | Provides A2A-compliant agent discovery services, including endpoints for retrieving Agent Cards,… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.
