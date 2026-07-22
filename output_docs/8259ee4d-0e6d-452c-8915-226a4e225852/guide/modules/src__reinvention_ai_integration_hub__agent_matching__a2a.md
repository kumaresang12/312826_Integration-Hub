# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a`

_Domain hint: `Distributed agent-to-agent (A2A) protocol communication and agent discovery/matching`_

## Responsibility

Implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem, providing three cooperating components: a `discovery_service` that exposes FastAPI endpoints for advertising and discovering agent cards from the registry, an `A2AClientAgent` that delegates tasks to remote agents based on requirements and tracks their lifecycle, and an `A2ASDKAdapter` that bridges the project's internal A2A protocol types with the official `a2a-sdk` types for interoperability. The module appears isolated in the current dependency graph but internally composes registry lookups, HTTP-based task delegation, and SDK type conversion into a unified agent-to-agent communication layer.

## Public surface

- `discovery_service`
- `a2a_client_agent`
- `a2a_sdk_adapter`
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
- `a2a.client`
- `a2a.types`
- `agent_matching.single_shot_agent_matcher`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the agent-to-agent (a2a) matching module. It cons… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements an A2A (Agent-to-Agent) protocol client that handles task delegation, discovery, and l… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | Provides an adapter class that converts between custom A2A protocol types and official a2a-sdk ty… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | Provides A2A (Agent-to-Agent) protocol discovery services for building, serving, and discovering… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.
