# Module — `src/reinvention_ai_integration_hub/helpers`

_Domain hint: `AI agent orchestration / streaming LLM integration and journey execution infrastructure`_

## Responsibility

Provides shared helper utilities for the reinvention AI integration hub, including SSE stream response formatting and enrichment (`StreamResponseBuilder`), lifecycle event construction and mapping (`EventBuilder`, `EventMapper`), fluent metadata construction (`MetadataBuilder`), Claude Agent Skill loading with front-matter parsing and hot-reload (`ClaudeSkillLoader`), stateless journey context extraction from conversation history (`JourneyContextTracker`), and a standalone script for populating marketplace metadata for agents in the database (`MarketplaceInfoPopulator`). These helpers form the reusable formatting, metadata, event, and skill-loading substrate consumed across the hub's streaming and journey execution flows.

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

## Collaborators

- `utils.control_team_event_emitter`
- `services.form_metadata_extractor`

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

See also: [Modules index](index.md) — every module in this run.
