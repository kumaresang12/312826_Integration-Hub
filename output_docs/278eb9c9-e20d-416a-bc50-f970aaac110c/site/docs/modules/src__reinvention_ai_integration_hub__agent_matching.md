# Module — `src/reinvention_ai_integration_hub/agent_matching`

_Domain hint: `AI agent orchestration / workflow-to-agent assignment for an integration hub`_

## Responsibility

Provides agent-to-workflow-step matching capabilities, offering two complementary strategies: a two-stage `HybridAgentMatcher` that first uses an LLM to infer required skills per step then performs A2A capability matching against the agent registry, and a `SingleShotAgentMatcher` that sends the full agent catalogue and workflow to an LLM in one call for ranked recommendations. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) used to represent workflow steps with dependencies, ranked agent candidates, and final matching results with error handling.

## Public surface

- `WorkflowStep`
- `RankedAgent`
- `StepAgentMatch`
- `HybridAgentMatcherError`
- `HybridAgentMatcherResult`
- `HybridAgentMatcher`
- `SingleShotAgentMatcher`
- `SingleShotAgentMatcherError`

## Collaborators

- `agent_matching.a2a.a2a_client_agent`
- `core.mcp_connector`
- `models.agent_registry`
- `models.chat_completion`
- `repositories.tenant_config_repository`
- `services.agent_registry_service`
- `prompts.skill_inference`
- `prompts.agent_ranking`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | This file defines data models for agent matching workflows, including workflow steps, agent ranki… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | This file implements a hybrid agent matching system that combines LLM-based skill inference with… | `HybridAgentMatcher`, `HybridAgentMatcherResult` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | Implements a single-shot LLM-based agent matcher that sends the entire agent catalogue and all wo… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |

---

See also: [Modules index](index.md) — every module in this run.
