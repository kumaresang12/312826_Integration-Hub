# Module — `src/reinvention_ai_integration_hub/helpers`

_Domain hint: `AI agent journey execution, streaming orchestration, and integration hub infrastructure`_

## Responsibility

Provides a collection of shared helper utilities supporting the integration hub's journey execution and streaming infrastructure. Includes builders for structured lifecycle events (`EventBuilder`, `EventMapper`), metadata construction (`MetadataBuilder`), SSE stream enrichment (`StreamResponseBuilder`), Claude Agent Skill loading with hot-reload and YAML front-matter parsing (`ClaudeSkillLoader`), stateless journey step tracking from conversation history (`JourneyContextTracker`), and a standalone database utility for populating marketplace agent metadata (`MarketplaceInfoPopulator`). The module is graph-isolated (no declared fan-in/fan-out), but internally cross-references reveal that `stream_response_builder` composes `event_builder`, `journey_context_tracker`, and `metadata_builder`, while `event_builder` builds on `metadata_builder`, forming a small internal dependency chain around event and stream orchestration.

## Public surface

- `stream_response_builder`
- `ResponseFormat`
- `StreamContext`
- `StreamResponseBuilder`
- `summarize_thinking`
- `EventBuilder`
- `EventMapper`
- `JourneyEventType`
- `StepEventType`
- `TaskType`
- `TaskResponse`
- `create_step_event`
- `MetadataContext`
- `MetadataBuilder`
- `build_metadata`
- `JourneyContextTracker`
- `ClaudeSkillLoader`
- `parse_front_matter`
- `get_skill_set`
- `load_journey_builder_skill`
- `load_ask_mode_skill`
- `MarketplaceInfoPopulator`

## Collaborators

- `helpers.event_builder`
- `helpers.metadata_builder`
- `helpers.journey_context_tracker`
- `helpers.stream_response_builder`
- `utils.control_team_event_emitter`
- `services.form_metadata_extractor`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/helpers/__init__.py` | This file serves as the package initializer for the helpers module. It imports and re-exports the… | `stream_response_builder` |
| `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py` | Provides utilities for loading Claude Agent Skills from markdown files with YAML front-matter par… | `ClaudeSkillLoader`, `parse_front_matter`, `get_skill_set`, … (+2) |
| `src/reinvention_ai_integration_hub/helpers/event_builder.py` | This file provides a comprehensive event building and mapping system for journey execution lifecy… | `JourneyEventType`, `StepEventType`, `TaskType`, … (+4) |
| `src/reinvention_ai_integration_hub/helpers/event_lifecycle_flow.txt` | This is a documentation file that describes the complete event lifecycle system architecture for… | — |
| `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py` | This file provides a stateless tracker for analyzing conversation history to identify the current… | `JourneyContextTracker` |
| `src/reinvention_ai_integration_hub/helpers/metadata_builder.py` | Provides a builder pattern implementation for constructing consistent metadata dictionaries acros… | `MetadataContext`, `MetadataBuilder`, `build_metadata` |
| `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py` | This file provides a utility to populate the marketplace_info JSONB column in the agent_registry… | `MarketplaceInfoPopulator`, `main` |
| `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py` | This file provides a builder class for wrapping and enriching Server-Sent Events (SSE) streams fr… | `ResponseFormat`, `StreamContext`, `StreamResponseBuilder`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
