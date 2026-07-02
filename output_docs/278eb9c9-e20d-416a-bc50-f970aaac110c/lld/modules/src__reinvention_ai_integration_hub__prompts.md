# Module — `src/reinvention_ai_integration_hub/prompts` (LLD)

The `src/reinvention_ai_integration_hub/prompts` module consolidates prompt templates and generation logic for six domain-specific AI capabilities: `agent_ranking`, `ask_mode_intent`, `evaluation_prompts`, `journey_synthesizer`, `skill_inference`, and `summarization`. It functions as a resource layer with zero fan-in and zero fan-out, indicating no direct dependency relationships with other modules in the system. This isolation suggests the module is designed to be imported ad hoc by future consumer components rather than participate in structured layering, though the current public surface exports nothing—consumer modules will likely reach into submodule internals or the design has yet to expose a stable API.

Most submodules remain placeholders: `ask_mode_intent.py`, `journey_synthesizer.py`, and `skill_inference.py` contain minimal or stub implementations, while `agent_ranking.py` and `evaluation_prompts.py` appear to define domain-specific prompt logic. The `__init__.py` aggregates these submodules but exports no symbols, leaving the module's intended consumption pattern unclear. The absence of external dependents means no other module currently relies on these prompts, raising the question of whether this is preparatory infrastructure or orphaned code awaiting integration.

For a detailed file-by-file breakdown of the seven Python files comprising this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/prompts`, which enumerates each submodule's role and current implementation status.

_Domain hint: `AI/LLM prompt engineering for an agent integration platform`_

## Responsibility

This module centralizes prompt templates and prompt-generation logic for various AI-driven capabilities in the reinvention AI integration hub, including agent ranking, ask-mode intent classification, evaluation, journey synthesis, skill inference, and summarization. It acts as a namespace-organized collection of prompt definitions, though most submodules are currently placeholders. The module is isolated in the dependency graph with no external fan-in or fan-out, suggesting it is a self-contained resource layer intended to be consumed by future components.

## At a glance

| Dimension | Value |
|---|---|
| Files | 7 |
| Public surface | 0 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__prompts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
