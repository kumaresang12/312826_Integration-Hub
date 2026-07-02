# Module — `src/reinvention_ai_integration_hub/prompts`

_Domain hint: `LLM prompt engineering / AI integration`_

## Responsibility

Central repository for prompt templates used across the AI integration hub, organizing prompts by functional area including agent ranking, journey synthesis, skill inference, summarization, ask-mode intent classification, and evaluation. Currently, most submodules are placeholders, with `ask_mode_intent` being the primary populated module providing the `ASK_MODE_INTENT_PROMPT` for classifying user queries as either contextual questions requiring RAG retrieval or general chat. The graph indicates this module is isolated, suggesting prompts are either not yet wired into consumers or accessed dynamically.

## Public surface

- `ASK_MODE_INTENT_PROMPT`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This file serves as the package initializer for the prompts module, consolidating imports from va… | — |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file appears to be a placeholder or empty module for agent ranking prompts within the reinve… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | Defines the intent classification prompt for ask mode, which instructs the LLM to categorize user… | `ASK_MODE_INTENT_PROMPT` |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file defines prompts used for evaluating AI-generated responses or outputs. It serves as a c… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file appears to be a placeholder or initialization file for journey synthesis prompts. It cu… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | This file appears to be a placeholder or template for skill inference prompts. It contains no imp… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file defines prompts and utilities for summarization tasks within the Reinvention AI Integra… | — |

---

See also: [Modules index](index.md) — every module in this run.
