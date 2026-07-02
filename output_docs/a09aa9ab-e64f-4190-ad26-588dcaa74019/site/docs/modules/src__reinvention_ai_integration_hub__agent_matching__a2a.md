# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a`

_Domain hint: `Agent-to-Agent (A2A) protocol integration and remote agent task delegation within an AI integration hub`_

## Responsibility

This module implements Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It provides three core capabilities: (1) a discovery service that builds and serves A2A-compliant Agent Cards via FastAPI REST endpoints, enabling agent discovery and skill-based matching against the agent registry; (2) an A2A client agent that delegates tasks to remote agents, managing the full task lifecycle including discovery, matching, execution, state tracking, and cancellation via httpx; and (3) an SDK adapter that provides bidirectional conversion between the project's custom A2A protocol types and the official `a2a-sdk` types for interoperability. The module appears isolated in the dependency graph (no fan-in/fan-out recorded), suggesting it is a self-contained integration layer.

## Public surface

- `AgentCardService`
- `get_agent_card_service`
- `get_well_known_agent_card`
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
- `agent_matching.single_shot_agent_matcher`
- `a2a-sdk (a2a.client, a2a.types)`
- `fastapi`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the agent-to-agent (a2a) matching module. It aggr… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | This file implements an A2A (Agent-to-Agent) client agent that handles task delegation to remote… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter class that converts between custom A2A protocol types and official… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements an A2A (Agent-to-Agent) protocol discovery service that builds, serves, and… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.
