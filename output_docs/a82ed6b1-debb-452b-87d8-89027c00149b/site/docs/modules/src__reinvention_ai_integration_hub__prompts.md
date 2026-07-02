# Module — `src/reinvention_ai_integration_hub/prompts`

_Domain hint: `LLM prompt templates for an AI agent integration hub`_

## Responsibility

This module is intended to be the central registry of prompt templates used by the Reinvention AI Integration Hub, grouping prompts for tasks such as agent ranking, journey synthesis, skill inference, summarization, ask-mode intent detection, and evaluation. The package `__init__.py` re-exports submodules `agent_ranking`, `journey_synthesizer`, `skill_inference`, and `summarization` for downstream consumption. In its current state, however, the submodules are placeholders with no implementations, and the module is graph-isolated (no fan-in or fan-out), meaning nothing yet imports from it and it depends on nothing.

## Public surface

- `agent_ranking`
- `journey_synthesizer`
- `skill_inference`
- `summarization`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This file serves as the package entry point for the prompts module, aggregating and re-exporting… | `agent_ranking`, `journey_synthesizer`, `skill_inference`, … (+1) |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file appears to be a placeholder or container for agent ranking prompts. Given the empty chu… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | This file appears to be a placeholder or minimal module for handling ask mode intent prompts in t… | — |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file defines prompts for evaluation-related operations. It currently has no implementations… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file serves as a journey synthesizer prompt module, likely intended to contain prompts or lo… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | This file is responsible for handling skill inference prompts. It serves as a module within the p… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file appears to be a placeholder or empty module within the prompts package. It is intended… | — |

---

See also: [Modules index](index.md) — every module in this run.
