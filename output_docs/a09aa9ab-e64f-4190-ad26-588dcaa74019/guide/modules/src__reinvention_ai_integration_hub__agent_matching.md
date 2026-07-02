# Module — `src/reinvention_ai_integration_hub/agent_matching`

_Domain hint: `AI agent orchestration and workflow-step-to-agent assignment`_

## Responsibility

Provides agent matching capabilities for assigning AI agents to workflow steps within the reinvention AI integration hub. Offers two matching strategies: a hybrid two-stage approach (`HybridAgentMatcher`) that separates LLM-based skill inference from A2A capability-based agent matching, and a single-shot approach (`SingleShotAgentMatcher`) that performs skill inference and agent ranking in a single LLM call. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and error/result types used across both matching pipelines, integrating with agent registries, MCP connectors, and tenant configuration.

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
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | Implements a hybrid agent matching system that combines LLM-based skill inference with A2A (agent… | `HybridAgentMatcher`, `HybridAgentMatcherResult` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot LLM-based agent matching system that simultaneously infers rel… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |

---

See also: [Modules index](index.md) — every module in this run.
