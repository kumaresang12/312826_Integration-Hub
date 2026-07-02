# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching/a2a` module implements the Agent-to-Agent protocol layer, enabling both outbound task delegation to remote A2A-compliant agents and inbound discovery via standard Agent Card endpoints. Its public surface exports `A2AClientAgent` for lifecycle-tracked task delegation, `AgentCardService` for exposing local agent capabilities through discovery endpoints, and `A2ASDKAdapter` to bridge the project's custom A2A protocol models (from `models.a2a_protocol`) with the canonical `a2a-sdk` types. This adapter addresses a critical integration seam: the codebase maintains its own domain models for `DelegatedTask`, `TaskRequirements`, and `AgentMatch`, yet must serialize and deserialize to the SDK's type system when communicating over HTTP or invoking `a2a.client` methods.

The module exhibits zero fan-in and zero fan-out at the module level, indicating it is neither a dependency of sibling modules nor depends on other local subsystems; all five collaborators are either shared model packages (`models.a2a_protocol`, `models.agent_registry`), the agent registry service, the external `a2a-sdk`, or `fastapi` for endpoint construction. This isolation simplifies reasoning about protocol compliance but places the module at the boundary of the system's A2A integration surface. The twenty exported symbols span client operations (`TaskPriority`, `TaskDelegationError`), adapter functions (`get_sdk_adapter`), and discovery primitives (`get_agent_card_service`), forming a complete toolkit for bidirectional A2A workflows.

Consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/agent_matching/a2a` to review the four implementation files (`a2a_client_agent.py`, `a2a_sdk_adapter.py`, `discovery_service.py`, and the package initializer) and their individual responsibilities within the protocol layer.

_Domain hint: `Agent-to-agent (A2A) protocol integration and inter-agent task delegation/discovery`_

## Responsibility

Implements the Agent-to-Agent (A2A) protocol layer for the agent_matching subsystem, providing agent discovery (via Agent Cards and skill-based matching), a client for delegating tasks to remote agents with lifecycle tracking, and an adapter that bridges the project's custom A2A protocol models with the official `a2a-sdk` types. Together these components enable both exposing local agents through standard A2A discovery endpoints and delegating work to remote A2A-compliant agents over HTTP or the SDK.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 20 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the a2a (agent-to-agent) module within agent_matc… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements the A2A (Agent-to-Agent) protocol client for delegating tasks to remote agents. Manage… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | This file provides an adapter layer that bidirectionally converts between custom A2A protocol typ… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | Provides A2A-compliant agent discovery services, including endpoints for retrieving Agent Cards,… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
