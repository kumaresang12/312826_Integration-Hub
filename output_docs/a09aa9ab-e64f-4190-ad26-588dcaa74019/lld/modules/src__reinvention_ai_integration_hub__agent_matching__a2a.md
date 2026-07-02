# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching/a2a` module implements Agent-to-Agent protocol integration as a self-contained layer, bridging the project's internal agent registry with external A2A-compliant agents. It exports a public surface of 19 symbols across three services: `AgentCardService` and discovery endpoints (`get_well_known_agent_card`, `discover_agents`, `match_agents_by_skills`) handle inbound A2A protocol requests via FastAPI; `A2AClientAgent` manages outbound task delegation to remote agents using httpx for the full lifecycle (discovery, execution, state tracking, cancellation); and bidirectional SDK adapters convert between the custom `models.a2a_protocol` types and the official `a2a-sdk` library's `a2a.client` and `a2a.types` interfaces. The module collaborates with seven dependencies, including `services.agent_registry_service` for local agent metadata and `agent_matching.single_shot_agent_matcher` for skill-based routing.

The recorded fan-in and fan-out of zero indicate this module operates as an isolated integration boundary—no other modules within the system currently import its public surface, and it does not act as a composition root. This isolation suggests the A2A capabilities are either invoked via HTTP by external systems or remain underutilized within the codebase, limiting internal reuse of `A2AClientAgent` or `AgentCardService` for orchestrating multi-agent workflows. The four files—`__init__.py`, `a2a_client_agent.py`, `a2a_sdk_adapter.py`, and `discovery_service.py`—cleanly partition inbound discovery, outbound delegation, and protocol translation concerns.

Refer to the Codebase Guide entry for this module to see the complete file list and per-file responsibilities.

_Domain hint: `Agent-to-Agent (A2A) protocol integration and remote agent task delegation within an AI integration hub`_

## Responsibility

This module implements Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It provides three core capabilities: (1) a discovery service that builds and serves A2A-compliant Agent Cards via FastAPI REST endpoints, enabling agent discovery and skill-based matching against the agent registry; (2) an A2A client agent that delegates tasks to remote agents, managing the full task lifecycle including discovery, matching, execution, state tracking, and cancellation via httpx; and (3) an SDK adapter that provides bidirectional conversion between the project's custom A2A protocol types and the official `a2a-sdk` types for interoperability. The module appears isolated in the dependency graph (no fan-in/fan-out recorded), suggesting it is a self-contained integration layer.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 19 symbol(s) |
| Collaborators | 7 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the agent-to-agent (a2a) matching module. It aggr… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | This file implements an A2A (Agent-to-Agent) client agent that handles task delegation to remote… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter class that converts between custom A2A protocol types and official… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements an A2A (Agent-to-Agent) protocol discovery service that builds, serves, and… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
