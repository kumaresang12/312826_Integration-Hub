# Module — `src/reinvention_ai_integration_hub/agent_matching` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching` module orchestrates the assignment of AI agents to workflow steps through two distinct matching strategies, both built atop shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and error types exported in its public surface. `HybridAgentMatcher` implements a two-stage pipeline that first invokes an LLM prompt for skill inference, then delegates to `agent_matching.a2a.a2a_client_agent` for capability-based agent selection, while `SingleShotAgentMatcher` collapses skill inference and ranking into a single LLM call via `prompts.skill_inference` and `prompts.agent_ranking`. This design trades latency for robustness: the hybrid path can recover from partial failures in either stage, whereas the single-shot path offers lower round-trip cost but couples skill extraction tightly to ranking logic.

The module's fan-in and fan-out are both zero, signaling that no other module depends on it and it does not depend on peer modules — all eight collaborators are services, repositories, or models consumed via composition (`services.agent_registry_service`, `repositories.tenant_config_repository`, `models.agent_registry`, `models.chat_completion`, `core.mcp_connector`). This positioning suggests `agent_matching` is a feature endpoint rather than a shared library, invoked directly by higher-level orchestration code not yet visible in the dependency graph.

For file-level detail — including the shape of `HybridAgentMatcherResult` and the error-handling contract of both matcher implementations — consult the Codebase Guide entry for `agent_matching`, which enumerates all three files and their internal responsibilities.

_Domain hint: `AI agent orchestration and workflow-step-to-agent assignment`_

## Responsibility

Provides agent matching capabilities for assigning AI agents to workflow steps within the reinvention AI integration hub. Offers two matching strategies: a hybrid two-stage approach (`HybridAgentMatcher`) that separates LLM-based skill inference from A2A capability-based agent matching, and a single-shot approach (`SingleShotAgentMatcher`) that performs skill inference and agent ranking in a single LLM call. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and error/result types used across both matching pipelines, integrating with agent registries, MCP connectors, and tenant configuration.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 8 symbol(s) |
| Collaborators | 8 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `WorkflowStep`
- `RankedAgent`
- `StepAgentMatch`
- `HybridAgentMatcherError`
- `HybridAgentMatcherResult`
- `HybridAgentMatcher`
- `SingleShotAgentMatcherError`
- `SingleShotAgentMatcher`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | This file defines data models and exceptions for the agent matching system. It provides structure… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | Implements a hybrid agent matching system that combines LLM-based skill inference with A2A (agent… | `HybridAgentMatcher`, `HybridAgentMatcherResult` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot LLM-based agent matching system that simultaneously infers rel… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
