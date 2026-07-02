# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a`

_Domain hint: `Agent-to-Agent (A2A) protocol interoperability and agent discovery/task delegation within an AI integration hub`_

## Responsibility

This module implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` that builds and serves A2A-compliant Agent Cards via FastAPI endpoints and supports skill-based agent matching, (2) an `A2AClientAgent` that delegates tasks to remote agents by discovering matches, managing task lifecycle/state, and communicating over HTTP, and (3) an `A2ASDKAdapter` that bridges the project's internal A2A protocol models with the official `a2a-sdk` types for interoperability. The module appears isolated in the current graph, but internally it composes over `models.a2a_protocol`, `models.agent_registry`, and `services.agent_registry_service`.

## Public surface

- `discovery_service`
- `a2a_client_agent`
- `a2a_sdk_adapter`
- `AgentCardService`
- `get_agent_card_service`
- `discover_agents`
- `get_agent_card_by_id`
- `get_agent_skills`
- `match_agents_by_skills`
- `SkillMatchRequest`
- `SkillMatchResult`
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

## Collaborators

- `models.a2a_protocol`
- `models.agent_registry`
- `services.agent_registry_service`
- `a2a-sdk (a2a.client, a2a.types)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This is the package initialization file for the agent-to-agent (a2a) matching module. It serves a… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements an A2A (Agent-to-Agent) protocol client that enables task delegation, discovery, and e… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter layer for converting between custom A2A protocol types and the offi… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements the A2A (Agent-to-Agent) discovery service that builds, serves, and queries… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.
