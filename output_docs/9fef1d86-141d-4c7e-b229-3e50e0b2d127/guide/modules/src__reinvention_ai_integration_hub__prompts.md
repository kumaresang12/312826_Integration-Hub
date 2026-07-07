# Module — `src/reinvention_ai_integration_hub/prompts`

_Domain hint: `AI/LLM prompt engineering for an integration hub covering agent selection, user journey synthesis, skill inference, and content summarization`_

## Responsibility

This module centralizes prompt templates and prompt-generation utilities for the Reinvention AI Integration Hub, organizing them by functional area: agent ranking, ask-mode intent classification, evaluation, journey synthesis, skill inference, and summarization. It acts as a namespace package exposing these submodules via its `__init__.py`, though most submodules are currently placeholders awaiting implementation. The module is isolated in the dependency graph (no fan-in or fan-out), suggesting it is either not yet wired into consumers or is intended to be imported ad-hoc by higher-level AI orchestration components.

## Public surface

- `agent_ranking`
- `journey_synthesizer`
- `skill_inference`
- `summarization`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This file serves as the package initializer for the prompts module, aggregating and exposing prom… | `agent_ranking`, `journey_synthesizer`, `skill_inference`, … (+1) |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file defines prompts or utilities for ranking agents within the Reinvention AI Integration H… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | This file appears to be a placeholder or template for defining prompts related to 'ask mode inten… | — |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file is responsible for defining or organizing evaluation-related prompts for the AI integra… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file serves as a journey synthesizer module within the reinvention AI integration hub's prom… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | This file appears to be a placeholder or initialization file for skill inference prompts. It cont… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file appears to be a module for summarization-related prompts or functionality within the re… | — |

---

See also: [Modules index](index.md) — every module in this run.
