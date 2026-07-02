# Module — `src/reinvention_ai_integration_hub/prompts` (LLD)

The `src/reinvention_ai_integration_hub/prompts` module acts as a centralized registry for LLM prompt templates used throughout the AI agent integration hub, exporting four submodules (`agent_ranking`, `journey_synthesizer`, `skill_inference`, `summarization`) via its `__init__.py`. However, the module is currently graph-isolated with zero fan-in and zero fan-out, meaning no other module imports from it and it declares no dependencies—a signal that these templates are either pre-integration scaffolding or waiting to be wired into the orchestration layer. The public surface re-exports align with anticipated workflows (agent ranking, journey synthesis, skill inference, summarization), yet the substrate confirms that the submodules themselves remain placeholders with no implementations.

This isolation carries a navigation implication: engineers seeking active prompt logic will find stubs rather than concrete template strings or prompt-building functions. The presence of additional files like `ask_mode_intent.py` and `evaluation_prompts.py` (not re-exported in the public surface) suggests the module's intended scope extends beyond the four advertised capabilities, though none are yet consumable. Without fan-in, the module cannot influence runtime behavior; without fan-out, it avoids coupling to model clients or configuration layers that would typically inject these templates.

For a complete file inventory and per-file purpose statements, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/prompts`, which enumerates all seven Python files inside the directory.

_Domain hint: `LLM prompt templates for an AI agent integration hub`_

## Responsibility

This module is intended to be the central registry of prompt templates used by the Reinvention AI Integration Hub, grouping prompts for tasks such as agent ranking, journey synthesis, skill inference, summarization, ask-mode intent detection, and evaluation. The package `__init__.py` re-exports submodules `agent_ranking`, `journey_synthesizer`, `skill_inference`, and `summarization` for downstream consumption. In its current state, however, the submodules are placeholders with no implementations, and the module is graph-isolated (no fan-in or fan-out), meaning nothing yet imports from it and it depends on nothing.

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
| `src/reinvention_ai_integration_hub/prompts/__init__.py` | This file serves as the package entry point for the prompts module, aggregating and re-exporting… | `agent_ranking`, `journey_synthesizer`, `skill_inference`, … (+1) |
| `src/reinvention_ai_integration_hub/prompts/agent_ranking.py` | This file appears to be a placeholder or container for agent ranking prompts. Given the empty chu… | — |
| `src/reinvention_ai_integration_hub/prompts/ask_mode_intent.py` | This file appears to be a placeholder or minimal module for handling ask mode intent prompts in t… | — |
| `src/reinvention_ai_integration_hub/prompts/evaluation_prompts.py` | This file defines prompts for evaluation-related operations. It currently has no implementations… | — |
| `src/reinvention_ai_integration_hub/prompts/journey_synthesizer.py` | This file serves as a journey synthesizer prompt module, likely intended to contain prompts or lo… | — |
| `src/reinvention_ai_integration_hub/prompts/skill_inference.py` | This file is responsible for handling skill inference prompts. It serves as a module within the p… | — |
| `src/reinvention_ai_integration_hub/prompts/summarization.py` | This file appears to be a placeholder or empty module within the prompts package. It is intended… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__prompts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
