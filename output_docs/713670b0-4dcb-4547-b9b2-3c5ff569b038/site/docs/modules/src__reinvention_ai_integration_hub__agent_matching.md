# Module — `src/reinvention_ai_integration_hub/agent_matching`

_Domain hint: `AI agent orchestration and workflow routing`_

## Responsibility

Provides agent-to-workflow-step matching strategies for orchestrating multi-agent workflows. It defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`) and offers two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based matching per step, and `SingleShotAgentMatcher`, which uses a single LLM call to infer skills and rank agents across all workflow steps simultaneously. Both matchers integrate with the agent registry, tenant configuration, MCP connectors, and chat completion services to select and rank suitable agents, with fallback logic for robustness.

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

- `core.mcp_connector`
- `models.agent_registry`
- `models.chat_completion`
- `repositories.tenant_config_repository`
- `services.agent_registry_service`
- `agent_matching.a2a.a2a_client_agent`
- `prompts.skill_inference`
- `prompts.agent_ranking`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | This file defines data models for agent-workflow matching, including workflow steps, ranked agent… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | This file implements a hybrid agent matching system that combines LLM-based skill inference with… | `HybridAgentMatcher` |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | This file implements a single-shot agent matching strategy that uses a single LLM call to simulta… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |

---

See also: [Modules index](index.md) — every module in this run.
