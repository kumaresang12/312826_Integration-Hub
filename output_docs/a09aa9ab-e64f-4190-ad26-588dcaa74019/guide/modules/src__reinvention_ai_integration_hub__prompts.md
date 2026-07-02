# Module — `src/reinvention_ai_integration_hub/prompts`

_Domain hint: `LLM prompt engineering / AI agent orchestration templates`_

## Responsibility

Centralizes prompt templates and prompt-generation utilities used across the AI integration hub. The subpackage aggregates specialized prompt modules covering agent ranking, journey synthesis, skill inference, summarization, evaluation of AI outputs, and a placeholder for ask-mode intent classification. The `__init__.py` re-exports from these submodules to provide a single entry point for prompt access. The graph reports this module as isolated (no tracked internal fan-in/fan-out), suggesting it is either a leaf utility layer intended to be consumed by higher-level orchestration code not yet wired in, or its consumers import prompts dynamically.

## Public surface

- `agent_ranking`
- `journey_synthesizer`
- `skill_inference`
- `summarization`
- `evaluation_prompts`
- `ask_mode_intent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This module serves as the package initializer for the prompts subpackage, aggregating and exposin… | — |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file defines prompts or utilities for ranking agents within the AI integration hub. It likel… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | This file appears to be a placeholder or initialization module for ask mode intent functionality… | — |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file defines prompt templates for evaluating AI-generated outputs. It provides structured pr… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file defines prompts or utilities for synthesizing user journeys in the reinvention AI integ… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | Defines prompts and templates for skill inference operations within the AI integration hub. This… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file defines prompts and templates for summarization tasks within the Reinvention AI Integra… | — |

---

See also: [Modules index](index.md) — every module in this run.
