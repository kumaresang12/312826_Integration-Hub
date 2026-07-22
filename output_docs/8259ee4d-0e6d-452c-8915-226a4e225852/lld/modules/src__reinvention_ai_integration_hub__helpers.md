# Module — `src/reinvention_ai_integration_hub/helpers` (LLD)

The `src/reinvention_ai_integration_hub/helpers` module is a leaf utility package carrying a broad surface of cross-cutting concerns for the AI integration layer: skill loading, event lifecycle instrumentation, stream response shaping, and journey context extraction. With zero fan-in and zero fan-out at the module boundary, it sits isolated from the dependency graph, yet it collaborates with `utils.control_team_event_emitter` and `services.form_metadata_extractor` at the symbol level. Its public surface exports 22 names—`ClaudeSkillLoader`, `EventBuilder`, `EventMapper`, `StreamResponseBuilder`, `StreamContext`, `ResponseFormat`, and others—spanning disparate responsibilities that could warrant separate modules if cohesion becomes a concern.

The headline export is `stream_response_builder`, re-exposed via `__init__`, which provides SSE envelope construction for LLM outputs; consumers of skill loading (`load_journey_builder_skill`, `load_ask_mode_skill`) and event mapping typically bypass the package entry point and import helpers directly. `ClaudeSkillLoader` parses YAML front-matter from markdown files and supports hot-reload, while `EventBuilder` and `EventMapper` standardize lifecycle event dictionaries that flow to the control team emitter. `JourneyContextTracker` and `MetadataBuilder` round out the suite with stateless parsers for conversation history and metadata envelope generation. The module's isolation (zero dependents) suggests these utilities either serve a narrow set of callers outside the analyzed boundary or reflect recent extraction work not yet wired into the broader system.

For the eight files inside—including `claude_skill_loader.py`, `event_builder.py`, `journey_context_tracker.py`, and the CLI tool `marketplace_info_populator.py`—consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/helpers`, which enumerates each file's single responsibility and surface.

_Domain hint: `AI/LLM integration infrastructure — shared utilities for streaming responses, agent skill loading, event lifecycle tracking, and journey-building orchestration`_

## Responsibility

Provides a collection of cross-cutting helper utilities for the AI integration hub, including Claude Agent Skill loading with YAML front-matter parsing and hot-reload (`ClaudeSkillLoader`), standardized event lifecycle construction and mapping (`EventBuilder`, `EventMapper`), stateless journey/step context parsing from conversation history (`JourneyContextTracker`), consistent metadata dictionary generation (`MetadataBuilder`), SSE stream response construction and enrichment for LLM outputs (`StreamResponseBuilder`), and a CLI tool for populating marketplace info in the agent registry database (`MarketplaceInfoPopulator`). The package's `__init__` primarily re-exports `stream_response_builder` as its headline public surface, while the other helpers are imported directly by consumers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 22 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `stream_response_builder`
- `StreamResponseBuilder`
- `StreamContext`
- `ResponseFormat`
- `summarize_thinking`
- `ClaudeSkillLoader`
- `parse_front_matter`
- `get_skill_set`
- `load_journey_builder_skill`
- `load_ask_mode_skill`
- `EventBuilder`
- `EventMapper`
- `JourneyEventType`
- `StepEventType`
- `TaskType`
- `TaskResponse`
- `create_step_event`
- `JourneyContextTracker`
- `MetadataBuilder`
- `MetadataContext`
- `build_metadata`
- `MarketplaceInfoPopulator`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/helpers/__init__.py` | This is an initialization file for the helpers package that exposes stream response building func… | `stream_response_builder` |
| `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py` | Provides utilities for loading Claude Agent Skills from markdown files with YAML front-matter par… | `ClaudeSkillLoader`, `parse_front_matter`, `get_skill_set`, … (+2) |
| `src/reinvention_ai_integration_hub/helpers/event_builder.py` | Provides event building and mapping utilities for creating standardized lifecycle events (journey… | `JourneyEventType`, `StepEventType`, `TaskType`, … (+4) |
| `src/reinvention_ai_integration_hub/helpers/event_lifecycle_flow.txt` | This is a documentation file that describes the complete event lifecycle system flow, including h… | — |
| `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py` | This file provides stateless parsing and tracking of journey-building step context from conversat… | `JourneyContextTracker` |
| `src/reinvention_ai_integration_hub/helpers/metadata_builder.py` | This file provides a builder pattern implementation for creating consistent metadata dictionaries… | `MetadataContext`, `MetadataBuilder`, `build_metadata` |
| `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py` | This file provides a command-line tool and class for populating the marketplace_info JSONB field… | `MarketplaceInfoPopulator`, `main` |
| `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py` | This file is responsible for building, formatting, and enriching Server-Sent Events (SSE) respons… | `summarize_thinking`, `ResponseFormat`, `StreamContext`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__helpers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
