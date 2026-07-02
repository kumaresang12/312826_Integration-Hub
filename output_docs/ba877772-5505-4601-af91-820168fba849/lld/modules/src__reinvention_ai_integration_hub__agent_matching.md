# Module — `src/reinvention_ai_integration_hub/agent_matching` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching` module owns agent-to-workflow-step pairing logic, exposing two distinct matching strategies via `HybridAgentMatcher` and `SingleShotAgentMatcher`. Both consume workflow steps and an agent registry, returning ranked matches wrapped in `HybridAgentMatcherResult` or raising strategy-specific errors (`HybridAgentMatcherError`, `SingleShotAgentMatcherError`). The hybrid approach fuses LLM-driven skill inference with A2A capability scoring, while the single-shot variant issues one LLM call to rank all agents across steps, adding validation, dependency resolution, and retry logic. Shared data models—`WorkflowStep`, `RankedAgent`, `StepAgentMatch`—anchor both implementations and surface in the public API alongside the matcher classes.

Despite a well-defined eight-symbol public surface, the module currently exhibits zero fan-in and zero fan-out in the module dependency graph, signaling either incomplete instrumentation or genuinely isolated placement. The implementation files reference agent registry services, MCP connectors, tenant config repositories, and A2A clients, suggesting runtime collaboration that the static module graph has not yet captured. For a reviewer onboarding to this subsystem, the absence of recorded dependents raises the question of whether orchestration or workflow execution logic exists elsewhere but has not been analyzed, or whether this module remains under active integration.

Consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/agent_matching` to see the three constituent files—`agent_matching_models.py`, `hybrid_agent_matcher.py`, and `single_shot_agent_matcher.py`—and their per-file responsibilities.

_Domain hint: `AI agent orchestration / workflow-to-agent matching`_

## Responsibility

Provides agent matching strategies that pair workflow steps with suitable agents from a registry. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and exposes two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based scoring, and `SingleShotAgentMatcher`, which uses a single LLM call to rank agents across all steps with validation, dependency resolution, and retry logic. The module appears to be currently isolated in the module dependency graph (no fan-in or fan-out recorded), though its files reference agent registry services, MCP connectors, tenant config repositories, A2A clients, and prompt templates.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 8 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `WorkflowStep`
- `RankedAgent`
- `StepAgentMatch`
- `HybridAgentMatcherError`
- `HybridAgentMatcherResult`
- `HybridAgentMatcher`
- `SingleShotAgentMatcher`
- `SingleShotAgentMatcherError`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | This file defines data models for the agent matching subsystem, representing workflow steps, rank… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | Implements a hybrid agent matching strategy that combines LLM-based skill inference with A2A (Age… | `HybridAgentMatcher` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot agent matching strategy that uses a single LLM call to rank an… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
