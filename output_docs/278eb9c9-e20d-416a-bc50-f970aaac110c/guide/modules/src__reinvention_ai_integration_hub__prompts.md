# Module — `src/reinvention_ai_integration_hub/prompts`

_Domain hint: `AI/LLM prompt engineering for an agent integration platform`_

## Responsibility

This module centralizes prompt templates and prompt-generation logic for various AI-driven capabilities in the reinvention AI integration hub, including agent ranking, ask-mode intent classification, evaluation, journey synthesis, skill inference, and summarization. It acts as a namespace-organized collection of prompt definitions, though most submodules are currently placeholders. The module is isolated in the dependency graph with no external fan-in or fan-out, suggesting it is a self-contained resource layer intended to be consumed by future components.

## Collaborators

- `agent_ranking`
- `journey_synthesizer`
- `skill_inference`
- `summarization`
- `ask_mode_intent`
- `evaluation_prompts`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This file serves as the package initializer for the prompts module, aggregating and re-exporting… | — |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file defines prompts or logic for ranking agents within the AI integration hub. It likely pr… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | This file appears to be a placeholder or initialization module for the ask_mode_intent prompts fu… | — |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file defines prompts or templates used for evaluating AI model outputs, responses, or perfor… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file appears to be a placeholder or empty module for journey synthesis functionality within… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | This file appears to be a placeholder or minimal module for skill inference prompts. It currently… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file serves as a module for summarization-related prompt definitions or utilities within the… | — |

---

See also: [Modules index](index.md) — every module in this run.
