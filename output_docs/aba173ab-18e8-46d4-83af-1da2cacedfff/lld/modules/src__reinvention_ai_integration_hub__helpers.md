# Module — `src/reinvention_ai_integration_hub/helpers` (LLD)

The `src/reinvention_ai_integration_hub/helpers` module furnishes the reusable substrate for SSE streaming, event construction, and skill loading across the AI hub's journey execution flows. Its public surface exports 21 symbols—most prominently `StreamResponseBuilder` for SSE formatting, `EventBuilder` and `EventMapper` for lifecycle event assembly, `MetadataBuilder` for fluent metadata dictionaries, and `ClaudeSkillLoader` for hot-reloadable markdown-based agent skills. This collection of stateless utilities and builders deliberately avoids domain logic, offering formatting and enrichment primitives that higher-level orchestration modules compose into complete streaming and journey workflows.

Despite its foundational role, the module exhibits zero fan-in and zero fan-out in the dependency graph, signaling that upstream consumers import its symbols directly rather than depending on the helpers directory as a cohesive unit. The substrate shows two collaborators—`utils.control_team_event_emitter` and `services.form_metadata_extractor`—likely consumed by the `ClaudeSkillLoader` or metadata builders to emit lifecycle signals and extract form schema during skill initialization. The module also houses `MarketplaceInfoPopulator`, a standalone script for backfilling agent metadata in the database, demonstrating the module's dual function as both library and operational tooling.

For a detailed file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/helpers`, which enumerates all eight files including the event lifecycle documentation and the journey context tracker.

_Domain hint: `AI agent orchestration / streaming LLM integration and journey execution infrastructure`_

## Responsibility

Provides shared helper utilities for the reinvention AI integration hub, including SSE stream response formatting and enrichment (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), fluent metadata construction (`MetadataBuilder`), Claude Agent Skill loading with front-matter parsing and hot-reload (`ClaudeSkillLoader`), stateless journey context extraction from conversation history (`JourneyContextTracker`), and a standalone script for populating marketplace metadata for agents in the database (`MarketplaceInfoPopulator`). These helpers form the reusable formatting, metadata, event, and skill-loading substrate consumed across the hub's streaming and journey execution flows.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 21 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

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
| `src/reinvention_ai_integration_hub/helpers/__init__.py` | Serves as the package initializer for the helpers module, making the StreamResponseBuilder class… | `StreamResponseBuilder` |
| `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py` | This file is responsible for loading and caching Claude Agent Skills from markdown files, includi… | `ClaudeSkillLoader`, `parse_front_matter`, `get_skill_set`, … (+2) |
| `src/reinvention_ai_integration_hub/helpers/event_builder.py` | Provides a comprehensive event builder system for creating consistent lifecycle events during jou… | `JourneyEventType`, `StepEventType`, `TaskType`, … (+4) |
| `src/reinvention_ai_integration_hub/helpers/event_lifecycle_flow.txt` | Documentation file describing the event lifecycle system flow in the reinvention AI integration h… | — |
| `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py` | Provides a stateless tracker class that extracts the current journey building step and phase from… | `JourneyContextTracker` |
| `src/reinvention_ai_integration_hub/helpers/metadata_builder.py` | Provides a fluent builder API for creating consistent metadata dictionaries across different cont… | `MetadataContext`, `MetadataBuilder`, `build_metadata` |
| `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py` | This file populates marketplace metadata for AI agents in the database by loading marketplace dat… | `MarketplaceInfoPopulator`, `main` |
| `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py` | This file provides a comprehensive builder class for formatting and enriching Server-Sent Events… | `StreamResponseBuilder`, `ResponseFormat`, `StreamContext`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__helpers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
