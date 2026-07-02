# Module — `src/reinvention_ai_integration_hub/agent_matching` (LLD)

The `src/reinvention_ai_integration_hub/agent_matching` module owns the orchestration logic for assigning suitable agents to workflow steps, exposing a nine-symbol public surface that includes data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and two distinct matcher implementations. `HybridAgentMatcher` coordinates a two-stage pipeline: it first calls an LLM to infer required skills from a workflow step, then queries the A2A client to find agents whose advertised capabilities satisfy those skills, before ranking candidates via a final prompt. `SingleShotAgentMatcher` collapses skill inference, capability matching, and ranking into a single LLM call, sending the entire agent catalogue and all steps at once to enable simultaneous fallback and dependency resolution—a design trade-off that reduces round trips at the cost of larger token budgets and tighter coupling to the prompt structure.

With zero fan-in and zero fan-out this module sits as an isolated leaf in the module dependency graph, reached only through runtime composition rather than import-time edges. Its eight collaborators span agent registry models and services, the A2A client (`agent_matching.a2a.a2a_client_agent`), the MCP connector, tenant configuration repository, and the prompt templates `prompts.skill_inference` and `prompts.agent_ranking`. The narrow collaborator set and absence of degraded files suggest a focused responsibility, though reviewers onboarding should note that both matcher strategies embed assumptions about agent metadata schemas and prompt response formats that may require coordinated updates across the collaborator boundary.

For a file-level breakdown of `agent_matching_models.py`, `hybrid_agent_matcher.py`, and `single_shot_agent_matcher.py`, see the Codebase Guide entry for this module.

_Domain hint: `AI agent orchestration and workflow-to-agent assignment`_

## Responsibility

Provides agent matching capabilities that assign the most suitable agents to workflow steps. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and offers two matching strategies: a two-stage `HybridAgentMatcher` that combines LLM-based skill inference with A2A capability matching, and a `SingleShotAgentMatcher` that sends the full agent catalogue and all steps to an LLM in a single call for simultaneous skill inference and ranking with fallback and dependency resolution. Depends on the A2A client, MCP connector, agent registry models/services, tenant configuration, and prompt templates for skill inference and agent ranking.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 9 symbol(s) |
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
- `AgentMatch`
- `SingleShotAgentMatcher`
- `SingleShotAgentMatcherError`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | Defines data models for agent matching workflows, including representations for workflow steps, r… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | Implements a hybrid agent matching system that combines LLM-based skill inference with A2A (agent… | `HybridAgentMatcher`, `HybridAgentMatcherResult`, `StepAgentMatch`, … (+1) |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | Implements a single-shot LLM-based agent matcher that sends the full agent catalogue and all work… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__agent_matching.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
