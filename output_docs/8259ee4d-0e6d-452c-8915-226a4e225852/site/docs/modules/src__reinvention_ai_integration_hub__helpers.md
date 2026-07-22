# Module — `src/reinvention_ai_integration_hub/helpers`

_Domain hint: `AI/LLM integration infrastructure — shared utilities for streaming responses, agent skill loading, event lifecycle tracking, and journey-building orchestration`_

## Responsibility

Provides a collection of cross-cutting helper utilities for the AI integration hub, including Claude Agent Skill loading with YAML front-matter parsing and hot-reload (`ClaudeSkillLoader`), standardized event lifecycle construction and mapping (`EventBuilder`, `EventMapper`), stateless journey/step context parsing from conversation history (`JourneyContextTracker`), consistent metadata dictionary generation (`MetadataBuilder`), SSE stream response construction and enrichment for LLM outputs (`StreamResponseBuilder`), and a CLI tool for populating marketplace info in the agent registry database (`MarketplaceInfoPopulator`). The package's `__init__` primarily re-exports `stream_response_builder` as its headline public surface, while the other helpers are imported directly by consumers.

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

## Collaborators

- `utils.control_team_event_emitter`
- `services.form_metadata_extractor`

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

See also: [Modules index](index.md) — every module in this run.
