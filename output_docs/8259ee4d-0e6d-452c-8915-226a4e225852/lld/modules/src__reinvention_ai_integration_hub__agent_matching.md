# Module — `src/reinvention_ai_integration_hub/agent_matching` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching` module owns the logic that assigns AI agents to workflow steps, exporting a public surface of eight symbols: data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and two matcher strategies (`HybridAgentMatcher`, `SingleShotAgentMatcher`) with their corresponding error types. Both matchers depend on eight collaborators spanning the agent registry (`models.agent_registry`, `services.agent_registry_service`), LLM inference (`core.mcp_connector`, `models.chat_completion`), tenant configuration (`repositories.tenant_config_repository`), Agent-to-Agent capability probing (`agent_matching.a2a.a2a_client_agent`), and prompt templates (`prompts.skill_inference`, `prompts.agent_ranking`). The hybrid strategy performs per-step skill inference and A2A capability matching, while the single-shot matcher batches all steps into one LLM call and validates inter-agent dependencies such as the Code Builder/Deployer co-dependency constraint.

Fan-in and fan-out both register zero, indicating no module-level dependents or dependencies outside the immediate collaborator set—this module sits as a leaf in the dependency graph, consuming services but not exposing a module-level contract to other top-level packages. The collaborators span domain models, infrastructure (MCP connector), and prompt utilities, suggesting a composition of cross-cutting concerns rather than a layered hierarchy. The Codebase Guide entry for `agent_matching` enumerates the three files that implement these matchers and models.

_Domain hint: `AI agent orchestration and workflow-to-agent assignment`_

## Responsibility

Provides agent matching capabilities that assign the most suitable AI agents to workflow steps. It defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and offers two matcher strategies: a `HybridAgentMatcher` that combines LLM-based skill inference with Agent-to-Agent (A2A) capability matching per step, and a `SingleShotAgentMatcher` that performs skill inference and agent ranking for all workflow steps in a single LLM call, with validation against the agent registry and enforcement of inter-agent dependencies (e.g. Code Builder/Deployer co-dependencies).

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
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | This file implements a hybrid agent matcher that combines LLM-based skill inference with Agent-to… | `HybridAgentMatcher` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot LLM-based agent matcher that takes the full agent catalogue an… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
