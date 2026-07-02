# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching/a2a` module serves as the A2A protocol integration layer for the agent matching subsystem, exposing 21 public symbols across three tightly coupled services. Its `discovery_service` publishes FastAPI endpoints that render A2A-compliant Agent Cards and route skill-based matching requests (`match_agents_by_skills`, `SkillMatchRequest`) by composing over `models.agent_registry` and `services.agent_registry_service`. The `A2AClientAgent` implements the client-side lifecycle—discovering remote agents, delegating tasks over HTTP, and tracking state—while `A2ASDKAdapter` bridges the project's internal `models.a2a_protocol` types to the external `a2a-sdk` (`a2a.client`, `a2a.types`) for wire-level interoperability.

The module currently shows zero fan-in and zero fan-out in the dependency graph, suggesting it either sits at a deployment boundary or reflects incomplete graph capture—no other module in the substrate imports its `discover_agents` or `A2AClientAgent` exports. This isolation means readers cannot trace upstream callers or downstream side effects without inspecting runtime configurations or integration tests. The four collaborators listed are all internal models and services plus the external SDK, so the module acts as both an adapter façade and a protocol endpoint simultaneously.

For the complete file manifest and per-file responsibilities within `src/reinvention_ai_integration_hub/agent_matching/a2a`, consult the Codebase Guide entry for this module, which enumerates `discovery_service.py`, `a2a_client_agent.py`, `a2a_sdk_adapter.py`, and the package `__init__.py`.

_Domain hint: `Agent-to-Agent (A2A) protocol interoperability and agent discovery/task delegation within an AI integration hub`_

## Responsibility

This module implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem. It provides three core capabilities: (1) a `discovery_service` that builds and serves A2A-compliant Agent Cards via FastAPI endpoints and supports skill-based agent matching, (2) an `A2AClientAgent` that delegates tasks to remote agents by discovering matches, managing task lifecycle/state, and communicating over HTTP, and (3) an `A2ASDKAdapter` that bridges the project's internal A2A protocol models with the official `a2a-sdk` types for interoperability. The module appears isolated in the current graph, but internally it composes over `models.a2a_protocol`, `models.agent_registry`, and `services.agent_registry_service`.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 21 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This is the package initialization file for the agent-to-agent (a2a) matching module. It serves a… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements an A2A (Agent-to-Agent) protocol client that enables task delegation, discovery, and e… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter layer for converting between custom A2A protocol types and the offi… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements the A2A (Agent-to-Agent) discovery service that builds, serves, and queries… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
