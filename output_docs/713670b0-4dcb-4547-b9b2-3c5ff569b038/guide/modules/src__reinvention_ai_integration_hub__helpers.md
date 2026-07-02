# Module — `src/reinvention_ai_integration_hub/helpers`

_Domain hint: `AI agent orchestration and streaming response infrastructure for a journey-building integration hub`_

## Responsibility

Provides shared helper utilities for the reinvention_ai_integration_hub, centered on streaming response construction and event lifecycle management. It builds Server-Sent Event (SSE) streams from LLM outputs via `StreamResponseBuilder`, enriches them with structured metadata (`MetadataBuilder`) and journey/step lifecycle events (`EventBuilder`, `EventMapper`), and tracks conversational context through `JourneyContextTracker`. It also loads Claude Agent Skills with hot-reloading (`ClaudeSkillLoader`) and includes a standalone database utility (`MarketplaceInfoPopulator`) for populating agent marketplace metadata. The package exposes `stream_response_builder` as its primary public surface.

## Public surface

- `stream_response_builder`
- `StreamResponseBuilder`
- `StreamContext`
- `ResponseFormat`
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
- `JourneyContextTracker`
- `ClaudeSkillLoader`
- `parse_front_matter`
- `get_skill_set`
- `load_journey_builder_skill`
- `load_ask_mode_skill`
- `MarketplaceInfoPopulator`

## Collaborators

- `utils.control_team_event_emitter`
- `services.form_metadata_extractor`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/helpers/__init__.py` | This is a package initialization file for the helpers module that exports stream response buildin… | `stream_response_builder` |
| `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py` | This file provides utilities to load Claude Agent Skills from markdown files with YAML-like front… | `ClaudeSkillLoader`, `parse_front_matter`, `get_skill_set`, … (+2) |
| `src/reinvention_ai_integration_hub/helpers/event_builder.py` | This file provides event creation and mapping utilities for journey and step lifecycle events in… | `JourneyEventType`, `StepEventType`, `TaskType`, … (+4) |
| `src/reinvention_ai_integration_hub/helpers/event_lifecycle_flow.txt` | This is a documentation file that describes the complete event lifecycle system for the re:Invent… | — |
| `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py` | Provides a stateless tracker that parses conversation history to identify the current journey bui… | `JourneyContextTracker` |
| `src/reinvention_ai_integration_hub/helpers/metadata_builder.py` | This file provides a builder pattern implementation for creating consistent metadata dictionaries… | `MetadataContext`, `MetadataBuilder`, `build_metadata` |
| `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py` | This file provides a utility to populate marketplace_info JSONB fields in the agent_registry data… | `MarketplaceInfoPopulator`, `main` |
| `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py` | This file provides a comprehensive streaming response builder that wraps raw LLM streaming output… | `summarize_thinking`, `ResponseFormat`, `StreamContext`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
