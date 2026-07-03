# Module — `src/reinvention_ai_integration_hub/agent_matching`

_Domain hint: `AI agent orchestration and workflow-to-agent assignment`_

## Responsibility

Provides agent matching strategies that assign the most suitable AI agents to workflow steps. It defines shared data models (WorkflowStep, RankedAgent, StepAgentMatch, HybridAgentMatcherResult) and offers two matcher implementations: HybridAgentMatcher, which combines LLM-based skill inference with A2A capability-based matching, and SingleShotAgentMatcher, which performs skill inference and agent ranking for all steps in a single LLM call. Both matchers validate against an agent registry, resolve step dependencies, and provide error handling and fallback behavior.

## Public surface

- `WorkflowStep`
- `RankedAgent`
- `StepAgentMatch`
- `HybridAgentMatcherError`
- `HybridAgentMatcherResult`
- `HybridAgentMatcher`
- `SingleShotAgentMatcherError`
- `SingleShotAgentMatcher`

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
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | This file defines data models and exceptions for the agent matching system. It provides structure… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | This file implements a hybrid agent matcher that combines LLM-based skill inference with Agent-to… | `HybridAgentMatcher` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot LLM-based agent matching strategy that uses one LLM call to si… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |

---

See also: [Modules index](index.md) — every module in this run.
