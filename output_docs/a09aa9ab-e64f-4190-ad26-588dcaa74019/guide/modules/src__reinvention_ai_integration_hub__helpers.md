# Module — `src/reinvention_ai_integration_hub/helpers`

_Domain hint: `AI agent orchestration / conversational journey execution infrastructure`_

## Responsibility

Provides a collection of cross-cutting helper utilities for the AI integration hub, including: streaming LLM response transformation into SSE, standardized lifecycle event construction for journeys and steps, metadata dictionary building via a fluent builder pattern, Claude Agent Skills loading from markdown/YAML files with caching and hot-reload, journey conversation context tracking via regex parsing, and a database script for populating agent marketplace metadata. The `helpers` package publicly re-exports `stream_response_builder` for consumers. The graph block indicates no tracked inter-module edges, so collaborators are inferred from internal cross-file imports.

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
- `ClaudeSkillLoader`
- `get_skill_set`
- `load_journey_builder_skill`
- `load_ask_mode_skill`
- `parse_front_matter`
- `JourneyContextTracker`
- `MarketplaceInfoPopulator`

## Collaborators

- `utils.control_team_event_emitter`
- `services.form_metadata_extractor`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/helpers/__init__.py` | This file serves as the package initializer for the helpers module, making it a Python package. I… | `stream_response_builder` |
| `src/reinvention_ai_integration_hub/helpers/claude_skill_loader.py` | Provides a skill loader for Claude Agent Skills stored as markdown files with YAML front-matter.… | `_fold_continuations`, `parse_front_matter`, `ClaudeSkillLoader`, … (+3) |
| `src/reinvention_ai_integration_hub/helpers/event_builder.py` | Provides a comprehensive event building system for creating standardized lifecycle events for jou… | `JourneyEventType`, `StepEventType`, `TaskType`, … (+4) |
| `src/reinvention_ai_integration_hub/helpers/event_lifecycle_flow.txt` | This is a documentation file that describes the complete event lifecycle system flow, including e… | — |
| `src/reinvention_ai_integration_hub/helpers/journey_context_tracker.py` | This file provides a stateless helper class that tracks the current step in a journey-building co… | `JourneyContextTracker` |
| `src/reinvention_ai_integration_hub/helpers/metadata_builder.py` | This file provides a builder pattern implementation for creating consistent metadata dictionaries… | `MetadataContext`, `MetadataBuilder`, `build_metadata` |
| `src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py` | This file is responsible for populating the marketplace_info JSONB field in the agent_registry da… | `MarketplaceInfoPopulator`, `main` |
| `src/reinvention_ai_integration_hub/helpers/stream_response_builder.py` | This file provides a StreamResponseBuilder class responsible for transforming raw LLM streaming r… | `StreamResponseBuilder`, `StreamContext`, `ResponseFormat`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
