# Module — `src/reinvention_ai_integration_hub/agent_matching` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching` module provides agent-to-workflow assignment strategies, exposing two matcher implementations and a set of shared data models through its public surface of eight symbols. `HybridAgentMatcher` orchestrates a two-phase flow: LLM-driven skill inference via `prompts.skill_inference` followed by A2A capability-based matching through `agent_matching.a2a.a2a_client_agent`, while `SingleShotAgentMatcher` collapses both concerns into a single LLM call via `prompts.agent_ranking`. Both strategies validate against `models.agent_registry` and `services.agent_registry_service`, resolve step dependencies captured in the `WorkflowStep` model, and return `StepAgentMatch` or `HybridAgentMatcherResult` structures.

With zero fan-in and zero fan-out, this module sits as a leaf in the dependency graph—no other modules import its matchers, suggesting either recent introduction or that higher-level orchestration logic has not yet migrated to these strategies. The module pulls from eight collaborators spanning prompt templates, agent registry services, tenant configuration, and MCP connectivity, indicating it composes infrastructure concerns rather than defining them. The public surface cleanly separates error types (`HybridAgentMatcherError`, `SingleShotAgentMatcherError`) from data models, giving callers the precision needed to handle fallback and retry scenarios.

For the three files that implement these responsibilities—including `agent_matching_models.py`, `hybrid_agent_matcher.py`, and `single_shot_agent_matcher.py`—consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/agent_matching`, which enumerates each file's internal structure and purpose.

_Domain hint: `AI agent orchestration and workflow-to-agent assignment`_

## Responsibility

Provides agent matching strategies that assign the most suitable AI agents to workflow steps. It defines shared data models (WorkflowStep, RankedAgent, StepAgentMatch, HybridAgentMatcherResult) and offers two matcher implementations: HybridAgentMatcher, which combines LLM-based skill inference with A2A capability-based matching, and SingleShotAgentMatcher, which performs skill inference and agent ranking for all steps in a single LLM call. Both matchers validate against an agent registry, resolve step dependencies, and provide error handling and fallback behavior.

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
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot LLM-based agent matching strategy that uses one LLM call to si… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
