# Module — `src/reinvention_ai_integration_hub/agent_matching`

_Domain hint: `AI agent orchestration / workflow-to-agent matching`_

## Responsibility

Provides agent matching strategies that pair workflow steps with suitable agents from a registry. Defines shared data models (`WorkflowStep`, `RankedAgent`, `StepAgentMatch`, `HybridAgentMatcherResult`) and exposes two matcher implementations: `HybridAgentMatcher`, which combines LLM-based skill inference with A2A capability-based scoring, and `SingleShotAgentMatcher`, which uses a single LLM call to rank agents across all steps with validation, dependency resolution, and retry logic. The module appears to be currently isolated in the module dependency graph (no fan-in or fan-out recorded), though its files reference agent registry services, MCP connectors, tenant config repositories, A2A clients, and prompt templates.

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

See also: [Modules index](index.md) — every module in this run.
