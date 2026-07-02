# Module — `src/reinvention_ai_integration_hub/prompts` (LLD)

The `src/reinvention_ai_integration_hub/prompts` module centralizes prompt templates and generation utilities for the AI integration hub, exposing six named submodules (`agent_ranking`, `journey_synthesizer`, `skill_inference`, `summarization`, `evaluation_prompts`, `ask_mode_intent`) through its public surface. The graph reports zero fan-in and zero fan-out, indicating this module is structurally isolated: no tracked internal collaborators depend on it, and it depends on no other tracked modules. This pattern typically signals a leaf utility layer intended for consumption by orchestration code that either lies outside the analyzed codebase or imports prompts dynamically at runtime, bypassing static dependency edges.

The public surface re-exports prompt definitions from seven files, each scoped to a distinct AI capability—`agent_ranking.py` for ranking logic, `journey_synthesizer.py` for user journey construction, `skill_inference.py` for extracting inferred skills, `evaluation_prompts.py` for output quality assessment, and `ask_mode_intent.py` as a placeholder for intent classification. The `__init__.py` aggregates these exports into a single entry point, simplifying imports for consumers that need multiple prompt families. The absence of upstream dependents suggests that integration points may rely on string interpolation or dynamic module loading rather than explicit imports visible to static analysis.

For the complete file listing and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/prompts`.

_Domain hint: `LLM prompt engineering / AI agent orchestration templates`_

## Responsibility

Centralizes prompt templates and prompt-generation utilities used across the AI integration hub. The subpackage aggregates specialized prompt modules covering agent ranking, journey synthesis, skill inference, summarization, evaluation of AI outputs, and a placeholder for ask-mode intent classification. The `__init__.py` re-exports from these submodules to provide a single entry point for prompt access. The graph reports this module as isolated (no tracked internal fan-in/fan-out), suggesting it is either a leaf utility layer intended to be consumed by higher-level orchestration code not yet wired in, or its consumers import prompts dynamically.

## At a glance

| Dimension | Value |
|---|---|
| Files | 7 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__prompts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
