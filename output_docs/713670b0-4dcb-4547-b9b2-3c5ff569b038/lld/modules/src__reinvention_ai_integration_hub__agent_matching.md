# Module — `src/reinvention_ai_integration_hub/agent_matching` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching` module owns the selection and ranking logic for pairing agents with workflow steps in multi-agent orchestration scenarios. It exports eight symbols — three shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and two matcher implementations with their corresponding error types (`HybridAgentMatcher`, `SingleShotAgentMatcher`) — defining a public surface that downstream orchestrators can compose without reaching into internal matching heuristics. Both matchers depend on eight collaborators spanning the agent registry, tenant configuration, MCP connectors, and chat completion services, with additional coupling to `agent_matching.a2a.a2a_client_agent` and prompt modules for skill inference and ranking.

The fan-in and fan-out counts are both zero, indicating that no other module currently imports this matcher surface and this module does not re-export types from its dependencies. This isolation suggests the matchers are instantiated late in the composition root or invoked via reflection, which can obscure call chains during debugging. The `HybridAgentMatcher` performs per-step LLM inference followed by A2A capability matching, while `SingleShotAgentMatcher` collapses the entire workflow into one LLM prompt; this trade-off between granular control and reduced latency is left to the caller. Both implementations include fallback logic when skill inference or registry lookups fail, ensuring partial results surface rather than aborting orchestration mid-flight.

For the three concrete files backing these matchers and their shared models, consult the **Codebase Guide** entry for `agent_matching`, which enumerates each Python module and its purpose.

_Domain hint: `AI agent orchestration and workflow routing`_

## Responsibility

Provides agent-to-workflow-step matching strategies for orchestrating multi-agent workflows. It defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and offers two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based matching per step, and `SingleShotAgentMatcher`, which uses a single LLM call to infer skills and rank agents across all workflow steps simultaneously. Both matchers integrate with the agent registry, tenant configuration, MCP connectors, and chat completion services to select and rank suitable agents, with fallback logic for robustness.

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
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | This file defines data models for agent-workflow matching, including workflow steps, ranked agent… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | This file implements a hybrid agent matching system that combines LLM-based skill inference with… | `HybridAgentMatcher` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot agent matching strategy that uses a single LLM call to simulta… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
