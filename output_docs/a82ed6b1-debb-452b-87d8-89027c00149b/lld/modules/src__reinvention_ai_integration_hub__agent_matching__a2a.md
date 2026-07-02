# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching/a2a` module provides the core infrastructure for Agent-to-Agent protocol compliance, exposing three principal abstractions: `DiscoveryService` (implemented as `AgentCardService`) for publishing and skill-based agent matching, `A2AClientAgent` for HTTP-based task delegation and lifecycle tracking, and `A2ASDKAdapter` for bidirectional translation between the project's custom `a2a_protocol` models and the official `a2a-sdk` types. This adapter role is critical—it ensures that internal representations (`TaskRequirements`, `AgentMatch`, `DelegatedTask`) remain decoupled from the upstream SDK while maintaining wire-format compatibility. The module collaborates with six dependencies: three internal model namespaces (`models.a2a_protocol`, `models.agent_registry`), one service (`services.agent_registry_service`), one sibling matcher (`agent_matching.single_shot_agent_matcher`), and two external SDK packages (`a2a.client`, `a2a.types`).

Despite a robust public surface of 21 exports—including domain types (`SkillMatchRequest`, `TaskPriority`) and exceptions (`A2AClientAgentError`, `TaskDelegationError`)—the module currently registers zero fan-in and zero fan-out, signalling that it is not yet wired into the broader codebase. This isolation suggests that `a2a` is a candidate integration surface awaiting consumption by orchestration controllers or FastAPI route handlers; until then, its functionality remains latent. The lack of dependents does not indicate a design flaw but rather an incomplete integration phase, where the public surface exists to serve future callers.

For file-level detail and internal structure—including `a2a_client_agent.py`, `a2a_sdk_adapter.py`, `discovery_service.py`, and the re-export `__init__.py`—consult the Codebase Guide entry for this module.

_Domain hint: `Agent-to-Agent (A2A) protocol integration and multi-agent task delegation/discovery`_

## Responsibility

This module implements the Agent-to-Agent (A2A) protocol infrastructure for discovering, matching, and delegating tasks to remote agents. It exposes a `DiscoveryService` (via `AgentCardService`) for publishing A2A-compliant agent cards and matching agents by skills/capabilities, an `A2AClientAgent` for delegating tasks and tracking their lifecycle over HTTP, and an `A2ASDKAdapter` for bidirectional conversion between the project's custom `a2a_protocol` models and the official `a2a-sdk` types. The graph indicates it is currently isolated (no fan-in/fan-out), suggesting it is a self-contained integration surface intended to be consumed by higher-level orchestration layers or exposed via FastAPI endpoints.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 21 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the entry point for the agent-to-agent (A2A) matching module, re-exporting ke… | `DiscoveryService`, `A2AClientAgent`, `A2ASDKAdapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements a client agent for the A2A (Agent-to-Agent) protocol that handles task delegation, exe… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter between custom A2A protocol types and the official a2a-sdk types, e… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | This file implements the A2A (Agent-to-Agent) discovery service, providing endpoints and function… | `AgentCardService`, `SkillMatchRequest`, `SkillMatchResult`, … (+7) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
