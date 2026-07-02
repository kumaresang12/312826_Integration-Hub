# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching/a2a` module implements the Agent-to-Agent protocol integration layer, enabling both inbound agent discovery and outbound task delegation. It exposes three core surfaces: `A2AClientAgent` and `get_a2a_client_agent` for delegating work to remote agents, `AgentCardService` and `get_agent_card_service` for publishing and querying agent capabilities via FastAPI endpoints in `discovery_service`, and `A2ASDKAdapter` with `get_sdk_adapter` for bidirectional conversion between the project's internal `models.a2a_protocol` types and the official `a2a-sdk` types. This adapter strategy allows the hub to preserve its existing internal models while maintaining wire-level compatibility with external A2A participants.

The module shows zero fan-in and zero fan-out within the tracked graph, meaning no other modules currently import from `a2a` nor does `a2a` import from sibling modules under `agent_matching`. Its seven external collaborators—`models.a2a_protocol`, `models.agent_registry`, `services.agent_registry_service`, `a2a.client`, `a2a.types`, `fastapi`, and `httpx`—sit outside the immediate module tree, so this module functions as an isolated protocol bridge. The public surface of twelve symbols spans domain types (`TaskRequirements`, `TaskPriority`, `AgentMatch`, `DelegatedTask`) and error classes (`A2AClientAgentError`, `TaskDelegationError`), suggesting a complete task lifecycle API. The isolation implies that either the parent `agent_matching` package orchestrates calls into `a2a` through dynamic dispatch, or integration points have not yet been wired.

For the four files that compose this module—including `a2a_client_agent.py`, `a2a_sdk_adapter.py`, and `discovery_service.py`—consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/agent_matching/a2a`, which enumerates each file's purpose and internal structure.

_Domain hint: `Agent-to-Agent (A2A) protocol integration and agent discovery/matching within an AI agent orchestration hub`_

## Responsibility

Implements the Agent-to-Agent (A2A) protocol integration layer for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` exposing FastAPI endpoints for publishing Agent Cards and matching agents by skills, (2) an `A2AClientAgent` for delegating tasks to and executing work on remote agents following the A2A protocol, and (3) an `A2ASDKAdapter` that bidirectionally converts between the project's internal `a2a_protocol` models and the official `a2a-sdk` types. Together these enable both inbound agent discovery and outbound task delegation over A2A while preserving compatibility with existing internal models. The graph reports this module as isolated, so no other modules in the tracked graph currently import from or into it.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 20 symbol(s) |
| Collaborators | 7 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the a2a (agent-to-agent) module within the agent… | — |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements an A2A (Agent-to-Agent) protocol client that handles task delegation, agent discovery,… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | Provides bidirectional conversion between custom A2A protocol types and official a2a-sdk types, e… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements A2A (Agent-to-Agent) protocol discovery services for finding and serving age… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
