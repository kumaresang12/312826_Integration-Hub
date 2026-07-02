# Module — `src/reinvention_ai_integration_hub/prompts` (LLD)

The `src/reinvention_ai_integration_hub/prompts` module serves as the designated namespace for prompt templates and prompt-engineering logic across four functional areas: `agent_ranking`, `journey_synthesizer`, `skill_inference`, and `summarization`. These symbols form the public surface exported via `__init__.py`, establishing a single entry point for consuming code that needs templated LLM instructions. However, the substrate reveals zero fan-in and zero fan-out, meaning no other module currently imports from this package and it imports from none—a clear signal that this is scaffolding awaiting implementation rather than active infrastructure.

The isolation is deliberate: the module holds seven files organized by capability domain (`ask_mode_intent.py`, `evaluation_prompts.py`, and the four submodules matching the public surface), but most remain placeholder stubs with no exported logic. This gap between the declared public surface and the absent dependency edges suggests that prompt definitions have been architected in advance of the code that will consume them. For teams onboarding to prompt management, this disconnection means the module cannot yet guide you to its clients—you will need to anticipate which service layers or agent orchestrators will eventually depend on these templates once they are populated.

Consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/prompts` to see the full file manifest and understand which placeholder files correspond to each exported symbol.

_Domain hint: `AI/LLM prompt engineering for an AI integration hub`_

## Responsibility

This module is intended to house prompt templates and prompt-related logic for the reinvention AI integration hub, organized by functional area: `agent_ranking`, `journey_synthesizer`, `skill_inference`, `summarization`, `ask_mode_intent`, and `evaluation_prompts`. The package `__init__.py` aggregates these submodules as the central access point for prompt definitions. Currently the submodules are placeholders with no implementations, and the module is isolated in the dependency graph with no fan-in or fan-out, suggesting it is reserved scaffolding for future prompt engineering work.

## At a glance

| Dimension | Value |
|---|---|
| Files | 7 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `agent_ranking`
- `journey_synthesizer`
- `skill_inference`
- `summarization`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This is the prompts package initialization file that aggregates and exports various prompt-relate… | `agent_ranking`, `journey_synthesizer`, `skill_inference`, … (+1) |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file appears to be a placeholder or empty module for agent ranking functionality within the… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | This file defines prompts and intent classification logic for the 'ask mode' feature, which likel… | — |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file defines prompts or templates for evaluating AI-generated outputs or responses. It likel… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file appears to be a placeholder or empty module intended for journey synthesis functionalit… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | This file appears to be a placeholder or empty module within the prompts package, likely intended… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file serves as a module for summarization-related prompts or functionality within the reinve… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__prompts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
