# Module — `src/reinvention_ai_integration_hub/helpers` (LLD)

The `src/reinvention_ai_integration_hub/helpers` module assembles six distinct utilities that the integration hub's streaming orchestration and lifecycle management rely on: `StreamResponseBuilder` for SSE-formatted LLM output, `EventBuilder` and `EventMapper` for journey/step lifecycle event construction, `MetadataBuilder` for consistent metadata dictionaries, `ClaudeSkillLoader` for hot-reloading YAML-fronted skill definitions, and `JourneyContextTracker` for stateless progress inference from conversation history. Its public surface exports 22 symbols, including the core classes and enums like `ResponseFormat`, `JourneyEventType`, `StepEventType`, and `TaskType`, plus the standalone `create_step_event` factory and `summarize_thinking` transform. This breadth signals that `helpers` is a shared toolkit rather than a cohesive layer—each submodule addresses a different cross-cutting concern, and the package exists to prevent circular imports between orchestrator, agent, and service modules.

The module has zero fan-in and zero fan-out at the directory level, yet the substrate shows five internal collaborators: `event_builder`, `journey_context_tracker`, `metadata_builder`, `utils.control_team_event_emitter`, and `services.form_metadata_extractor`. This means the helpers depend on other parts of the hub but are not themselves depended upon as a module boundary—callers import individual helper classes directly. The absence of dependent modules suggests that consuming code reaches into `helpers` at the symbol level rather than treating it as a formal dependency, which is typical for utility collections. The standalone `populate_marketplace_info.py` CLI tool further underscores the module's grab-bag nature: it populates a Postgres agent registry but is unrelated to the streaming and event helpers sharing the same directory.

For the files, types, and initialization logic that wire these helpers together, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/helpers`, which enumerates all eight files and their purposes.

_Domain hint: `AI/LLM integration hub — streaming response orchestration, Claude Agent Skills, and journey/step lifecycle management`_

## Responsibility

Provides shared helper utilities for the reinvention_ai_integration_hub, including SSE stream response building (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), metadata assembly (`MetadataBuilder`), Claude Agent Skill loading with hot-reload and YAML front-matter parsing (`ClaudeSkillLoader`), stateless journey progress tracking from conversation history (`JourneyContextTracker`), and a standalone CLI tool (`populate_marketplace_info.py`) for populating agent marketplace metadata into a Postgres registry. Together these modules standardize how streaming LLM output, journey/step events, metadata, and skill definitions are produced and consumed across the hub.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 22 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `stream_response_builder`
- `StreamResponseBuilder`
- `ResponseFormat`
- `StreamContext`
- `summarize_thinking`
- `EventBuilder`
- `EventMapper`
- `JourneyEventType`
- `StepEventType`
- `TaskType`
- `TaskResponse`
- `create_step_event`
- `MetadataBuilder`
- `MetadataContext`
- `build_metadata`
- `ClaudeSkillLoader`
- `parse_front_matter`
- `get_skill_set`
- `load_journey_builder_skill`
- `load_ask_mode_skill`
- `JourneyContextTracker`
- `MarketplaceInfoPopulator`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/helpers/__init__.py` | Serves as the helpers package initialization file for the reinvention_ai_integration_hub module.… | `stream_response_builder` |
| `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py` | This file provides functionality for loading, parsing, and caching Claude Agent Skills and subski… | `ClaudeSkillLoader`, `parse_front_matter`, `get_skill_set`, … (+2) |
| `src/reinvention_ai_integration_hub/helpers/event_builder.py` | This file provides utilities for building and formatting structured lifecycle events for journey,… | `JourneyEventType`, `StepEventType`, `TaskType`, … (+4) |
| `src/reinvention_ai_integration_hub/helpers/event_lifecycle_flow.txt` | This is a documentation file that describes the complete event lifecycle system for journeys and… | — |
| `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py` | This file implements a stateless journey context tracker that analyzes conversation history to de… | `JourneyContextTracker` |
| `src/reinvention_ai_integration_hub/helpers/metadata_builder.py` | This file provides a builder pattern implementation for creating consistent metadata dictionaries… | `MetadataContext`, `MetadataBuilder`, `build_metadata` |
| `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py` | This file populates the marketplace_info JSONB column in the agent_registry database table by loa… | `MarketplaceInfoPopulator`, `main` |
| `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py` | Provides a StreamResponseBuilder class that processes and formats Server-Sent Events (SSE) stream… | `summarize_thinking`, `ResponseFormat`, `StreamContext`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__helpers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
