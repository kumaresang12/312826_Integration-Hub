# Module — `src/reinvention_ai_integration_hub/agent_matching/a2a` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching/a2a` module implements the Agent-to-Agent protocol integration layer, orchestrating distributed task delegation and agent discovery through three tightly composed components. It exposes a `discovery_service` with FastAPI endpoints for advertising and discovering agent cards, an `A2AClientAgent` that handles remote task delegation with lifecycle tracking, and an `A2ASDKAdapter` that bridges internal protocol types (`models.a2a_protocol`) with the official `a2a-sdk` for cross-system interoperability. The module's public surface of 23 symbols includes both high-level entry points like `get_a2a_client_agent` and granular types such as `TaskPriority`, `TaskRequirements`, and domain-specific exceptions (`TaskDelegationError`, `A2AClientAgentError`), reflecting a deliberate separation between coordination logic and protocol semantics.

Despite the rich public surface, this module exhibits zero fan-in and zero fan-out in the current dependency graph—a signal that it may serve as an optional integration point or that its adoption by sibling modules has not yet materialized. Its six collaborators span registry access (`services.agent_registry_service`, `models.agent_registry`), protocol definitions (`models.a2a_protocol`, `a2a.types`), and the single-shot matcher (`agent_matching.single_shot_agent_matcher`), yet no dependent modules consume its capabilities. This isolation suggests either an incomplete wiring to the broader agent matching pipeline or a standalone boundary intended for external A2A-compliant systems.

For the four files that implement discovery, delegation, and SDK adaptation, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/agent_matching/a2a`, which enumerates `discovery_service.py`, `a2a_client_agent.py`, `a2a_sdk_adapter.py`, and the package initializer.

_Domain hint: `Distributed agent-to-agent (A2A) protocol communication and agent discovery/matching`_

## Responsibility

Implements the Agent-to-Agent (A2A) protocol integration for the agent matching subsystem, providing three cooperating components: a `discovery_service` that exposes FastAPI endpoints for advertising and discovering agent cards from the registry, an `A2AClientAgent` that delegates tasks to remote agents based on requirements and tracks their lifecycle, and an `A2ASDKAdapter` that bridges the project's internal A2A protocol types with the official `a2a-sdk` types for interoperability. The module appears isolated in the current dependency graph but internally composes registry lookups, HTTP-based task delegation, and SDK type conversion into a unified agent-to-agent communication layer.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 23 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/a2a/__init__.py` | This file serves as the package initializer for the agent-to-agent (a2a) matching module. It cons… | `discovery_service`, `a2a_client_agent`, `a2a_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_client_agent.py` | Implements an A2A (Agent-to-Agent) protocol client that handles task delegation, discovery, and l… | `TaskPriority`, `TaskRequirements`, `AgentMatch`, … (+5) |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/a2a_sdk_adapter.py` | Provides an adapter class that converts between custom A2A protocol types and official a2a-sdk ty… | `A2ASDKAdapter`, `get_sdk_adapter` |
| `src/reinvention_ai_integration_hub/agent_matching/a2a/discovery_service.py` | Provides A2A (Agent-to-Agent) protocol discovery services for building, serving, and discovering… | `AgentCardService`, `get_agent_card_service`, `get_well_known_agent_card`, … (+7) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching__a2a.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
