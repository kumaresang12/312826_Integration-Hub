# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a`

_Domain hint: `Agent-to-Agent (A2A) protocol integration and multi-agent task delegation/discovery`_

## Responsibility

This module implements the Agent-to-Agent (A2A) protocol infrastructure for discovering, matching, and delegating tasks to remote agents. It exposes a `DiscoveryService` (via `AgentCardService`) for publishing A2A-compliant agent cards and matching agents by skills/capabilities, an `A2AClientAgent` for delegating tasks and tracking their lifecycle over HTTP, and an `A2ASDKAdapter` for bidirectional conversion between the project's custom `a2a_protocol` models and the official `a2a-sdk` types. The graph indicates it is currently isolated (no fan-in/fan-out), suggesting it is a self-contained integration surface intended to be consumed by higher-level orchestration layers or exposed via FastAPI endpoints.

## Public surface

- `DiscoveryService`
- `A2AClientAgent`
- `A2ASDKAdapter`
- `AgentCardService`
- `SkillMatchRequest`
- `SkillMatchResult`
- `TaskPriority`
- `TaskRequirements`
- `AgentMatch`
- `DelegatedTask`
- `A2AClientAgentError`
- `TaskDelegationError`
- `get_a2a_client_agent`
- `get_sdk_adapter`
- `get_agent_card_service`
- `get_well_known_agent_card`
- `get_agent_card_litellm`
- `discover_agents`
- `get_agent_card_by_id`
- `get_agent_skills`
- `match_agents_by_skills`

## Collaborators

- `models.a2a_protocol`
- `models.agent_registry`
- `services.agent_registry_service`
- `a2a.client (a2a-sdk)`
- `a2a.types (a2a-sdk)`
- `agent_matching.single_shot_agent_matcher`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the entry point for the agent-to-agent (A2A) matching module, re-exporting ke… | `DiscoveryService`, `A2AClientAgent`, `A2ASDKAdapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements a client agent for the A2A (Agent-to-Agent) protocol that handles task delegation, exe… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter between custom A2A protocol types and the official a2a-sdk types, e… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements the A2A (Agent-to-Agent) discovery service, providing endpoints and function… | `AgentCardService`, `SkillMatchRequest`, `SkillMatchResult`, … (+7) |

---

See also: [Modules index](index.md) — every module in this run.
