# Module — `src/reinvention_ai_integration_hub/agent_matching` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching` module encapsulates the system's capability to assign AI agents to workflow steps, exposing two distinct matching strategies through a clean eight-symbol public surface. `HybridAgentMatcher` implements a two-stage pipeline—first invoking an LLM via `prompts.skill_inference` to extract required capabilities per `WorkflowStep`, then querying `agent_matching.a2a.a2a_client_agent` and `models.agent_registry` to perform A2A capability matching—while `SingleShotAgentMatcher` collapses the process into a single LLM call that receives the full agent catalogue and workflow description. Both return `StepAgentMatch` instances containing `RankedAgent` lists and explicit error types (`HybridAgentMatcherError`, `SingleShotAgentMatcherError`) for robust failure handling.

With zero fan-in and zero fan-out, this module occupies an isolated position in the dependency graph, suggesting it serves as a callable utility invoked by orchestration layers not yet visible in the substrate. Its eight collaborators span prompt templates (`prompts.agent_ranking`), infrastructure (`core.mcp_connector`, `repositories.tenant_config_repository`), and domain models (`models.chat_completion`, `services.agent_registry_service`), yet no other modules currently depend on `WorkflowStep` or `HybridAgentMatcherResult`—a pattern that may indicate recent extraction or deferred integration into broader workflows.

For file-level details and per-file purpose summaries, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/agent_matching`, which enumerates all three implementation files and their specific responsibilities within the matching strategies.

_Domain hint: `AI agent orchestration / workflow-to-agent assignment for an integration hub`_

## Responsibility

Provides agent-to-workflow-step matching capabilities, offering two complementary strategies: a two-stage `HybridAgentMatcher` that first uses an LLM to infer required skills per step then performs A2A capability matching against the agent registry, and a `SingleShotAgentMatcher` that sends the full agent catalogue and workflow to an LLM in one call for ranked recommendations. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) used to represent workflow steps with dependencies, ranked agent candidates, and final matching results with error handling.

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
- `SingleShotAgentMatcher`
- `SingleShotAgentMatcherError`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | This file defines data models for agent matching workflows, including workflow steps, agent ranki… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | This file implements a hybrid agent matching system that combines LLM-based skill inference with… | `HybridAgentMatcher`, `HybridAgentMatcherResult` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | Implements a single-shot LLM-based agent matcher that sends the entire agent catalogue and all wo… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
