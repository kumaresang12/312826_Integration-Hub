# Module — `src/reinvention_ai_integration_hub/agent_matching`

_Domain hint: `AI agent orchestration and workflow-to-agent assignment`_

## Responsibility

Provides agent matching capabilities that assign the most suitable agents to workflow steps. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and offers two matching strategies: a two-stage `HybridAgentMatcher` that combines LLM-based skill inference with A2A capability matching, and a `SingleShotAgentMatcher` that sends the full agent catalogue and all steps to an LLM in a single call for simultaneous skill inference and ranking with fallback and dependency resolution. Depends on the A2A client, MCP connector, agent registry models/services, tenant configuration, and prompt templates for skill inference and agent ranking.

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
| `src/reinvention_ai_integration_hub/agent_matching/agent_matching_models.py` | Defines data models for agent matching workflows, including representations for workflow steps, r… | `WorkflowStep`, `RankedAgent`, `StepAgentMatch`, … (+2) |
| `src/reinvention_ai_integration_hub/agent_matching/hybrid_agent_matcher.py` | Implements a hybrid agent matching system that combines LLM-based skill inference with A2A (agent… | `HybridAgentMatcher`, `HybridAgentMatcherResult`, `StepAgentMatch`, … (+1) |
| `src/reinvention_ai_integration_hub/agent_matching/single_shot_agent_matcher.py` | Implements a single-shot LLM-based agent matcher that sends the full agent catalogue and all work… | `SingleShotAgentMatcherError`, `SingleShotAgentMatcher` |

---

See also: [Modules index](index.md) — every module in this run.
