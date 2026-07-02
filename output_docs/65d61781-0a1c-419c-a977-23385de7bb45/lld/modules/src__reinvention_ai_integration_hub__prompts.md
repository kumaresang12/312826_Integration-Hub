# Module — `src/reinvention_ai_integration_hub/prompts` (LLD)

The `src/reinvocation_ai_integration_hub/prompts` module acts as a centralized prompt library for LLM-driven features across the integration hub, organizing templates by functional area—agent ranking, journey synthesis, skill inference, summarization, evaluation, and ask-mode intent classification. Its public surface exposes a single symbol, `ASK_MODE_INTENT_PROMPT`, which lives in `ask_mode_intent.py` and instructs the LLM to distinguish contextual questions requiring RAG retrieval from general chat. Most sibling files (`agent_ranking.py`, `journey_synthesizer.py`, `skill_inference.py`) remain placeholders, signaling that the prompt taxonomy is defined but not yet populated.

The graph reveals zero fan-in and zero fan-out—no other module statically imports from this library, and it declares no dependencies. This isolation suggests prompts are either consumed dynamically at runtime (via string keys or reflection) or have not yet been wired into their intended consumers. The lack of static collaborators means changes to prompt templates carry no compile-time ripple effects, but it also obscures which features depend on which templates, making impact analysis harder during refactors.

For a complete file listing and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvocation_ai_integration_hub/prompts`.

_Domain hint: `LLM prompt engineering / AI integration`_

## Responsibility

Central repository for prompt templates used across the AI integration hub, organizing prompts by functional area including agent ranking, journey synthesis, skill inference, summarization, ask-mode intent classification, and evaluation. Currently, most submodules are placeholders, with `ask_mode_intent` being the primary populated module providing the `ASK_MODE_INTENT_PROMPT` for classifying user queries as either contextual questions requiring RAG retrieval or general chat. The graph indicates this module is isolated, suggesting prompts are either not yet wired into consumers or accessed dynamically.

## At a glance

| Dimension | Value |
|---|---|
| Files | 7 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__prompts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
