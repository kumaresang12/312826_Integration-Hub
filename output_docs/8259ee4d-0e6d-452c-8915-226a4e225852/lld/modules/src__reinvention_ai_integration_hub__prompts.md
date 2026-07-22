# Module — `src/reinvention_ai_integration_hub/prompts` (LLD)

The `src/reinvention_ai_integration_hub/prompts` module consolidates prompt templates and generation logic for the hub's AI features, partitioning them by functional area—`agent_ranking`, `journey_synthesizer`, `skill_inference`, and `summarization` are all re-exported through the package's public surface. This design keeps prompt engineering concerns colocated and provides a single import point for orchestration layers that need to drive LLM interactions. However, the module currently sits in complete isolation: zero fan-in and zero fan-out mean no other module in the codebase imports from it, and it imports nothing itself. That suggests either the prompt utilities are invoked dynamically (by path or late binding) or the wiring to consumers has not yet landed.

Seven files populate the directory, including `__init__.py` and six submodules covering agent ranking, ask-mode intent classification, evaluation, journey synthesis, skill inference, and summarization. Several of these are documented as placeholders awaiting implementation, so the public surface may expand as the prompt catalog matures. The isolation is a double-edged sword: it guarantees the module cannot introduce cyclic dependencies or layer violations, but it also means a reviewer must trace import statements in higher-level orchestration code—or search for string-based references—to confirm where these prompts are actually consumed.

For file-level detail and per-file purposes, see the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/prompts`.

_Domain hint: `AI/LLM prompt engineering for an integration hub covering agent selection, user journey synthesis, skill inference, and content summarization`_

## Responsibility

This module centralizes prompt templates and prompt-generation utilities for the Reinvention AI Integration Hub, organizing them by functional area: agent ranking, ask-mode intent classification, evaluation, journey synthesis, skill inference, and summarization. It acts as a namespace package exposing these submodules via its `__init__.py`, though most submodules are currently placeholders awaiting implementation. The module is isolated in the dependency graph (no fan-in or fan-out), suggesting it is either not yet wired into consumers or is intended to be imported ad-hoc by higher-level AI orchestration components.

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
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This file serves as the package initializer for the prompts module, aggregating and exposing prom… | `agent_ranking`, `journey_synthesizer`, `skill_inference`, … (+1) |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file defines prompts or utilities for ranking agents within the Reinvention AI Integration H… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | This file appears to be a placeholder or template for defining prompts related to 'ask mode inten… | — |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file is responsible for defining or organizing evaluation-related prompts for the AI integra… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file serves as a journey synthesizer module within the reinvention AI integration hub's prom… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | This file appears to be a placeholder or initialization file for skill inference prompts. It cont… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file appears to be a module for summarization-related prompts or functionality within the re… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__prompts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
