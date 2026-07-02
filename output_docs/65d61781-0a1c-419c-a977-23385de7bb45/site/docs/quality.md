# Multi-tenant AI agent orchestration and workflow execution — an 'Integration Hub / Journey Builder' that plans, matches, and durably executes agentic journeys across LLM providers, MCP tools, and enterprise SaaS connectors (Salesforce, ServiceNow, Zendesk), with ITSM remediation and enterprise-knowledge chat as primary use cases Documentation — Quality and coverage

<!-- alpha8-narrative:overview -->
## Overview

This page reports how thoroughly the documentation pipeline analyzed the repository. The system processed 585 files and extracted 139 distinct entities — classes, functions, and other code structures — along with 110 modules that organize the codebase. The pipeline also identified 66 routes with full detail records, indicating complete coverage of the application's HTTP surface area.

The embedding count of 2742 reflects the number of semantic chunks generated for search and navigation. This typically exceeds entity count because the pipeline breaks down larger structures like modules and classes into searchable fragments. The degraded status is false with no degraded reasons listed, meaning the analysis completed without falling back to partial or lower-fidelity extraction modes.

Use the tables below to understand which files contributed entities, which routes were mapped, and where gaps might exist. If certain directories or patterns are under-represented, consider whether pipeline configuration needs adjustment or whether those areas genuinely contain less documentable code.
<!-- /alpha8-narrative:overview -->
This page measures how well the codebase **explains itself** to future readers. The signals are derived from facts the upstream agents already extract — no extra LLM calls — so they're stable across re-runs and citation-friendly.

## Documentation coverage

| Signal | Documented | Total | Coverage |
|---|---|---|---|
| Public functions / classes with a docstring | 1534 | 1979 | 78% |
| HTTP routes with a handler docstring | 62 | 66 | 94% |
| Entity fields with a description | 0 | 974 | 0% |
| Modules with a README | 22 | 109 | 20% |
| Public symbols referenced from a test file | 318 | 1233 | 26% |

### Undocumented public symbols

First 12 of 445 undocumented symbols (public-name heuristic).

| Symbol | Kind | Source |
|---|---|---|
| `db_configration/setup_database.py::main` | `function` | `db_configration/setup_database.py:480` |
| `event-library/src/event_library/config.py::Settings` | `class` | `event-library/src/event_library/config.py:4` |
| `event-library/src/event_library/config.py::Settings.Config` | `class` | `event-library/src/event_library/config.py:8` |
| `event-library/src/event_library/event_service.py::KafkaEventService` | `class` | `event-library/src/event_library/event_service.py:206` |
| `event-library/src/event_library/publish_service.py::KafkaPublishService.close` | `function` | `event-library/src/event_library/publish_service.py:192` |
| `migrations/versions/0002_seed_baseline_data.py::upgrade` | `function` | `migrations/versions/0002_seed_baseline_data.py:90` |
| `migrations/versions/0002_seed_baseline_data.py::downgrade` | `function` | `migrations/versions/0002_seed_baseline_data.py:302` |
| `spikes/HUB-001/backend/app/schemas/events.py::CorrelationIds.Config` | `class` | `spikes/HUB-001/backend/app/schemas/events.py:17` |
| `spikes/HUB-001/backend/app/schemas/events.py::BaseEvent.Config` | `class` | `spikes/HUB-001/backend/app/schemas/events.py:45` |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py::Step.Config` | `class` | `spikes/HUB-001/backend/app/schemas/plan_schema.py:16` |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py::PlanMetadata.Config` | `class` | `spikes/HUB-001/backend/app/schemas/plan_schema.py:37` |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py::Plan.Config` | `class` | `spikes/HUB-001/backend/app/schemas/plan_schema.py:56` |

### Routes without a handler docstring

First 4 of 4 undocumented routes.

| Method | Path | Handler | Source |
|---|---|---|---|
| `GET` | `/health` | `spikes/SHARED-002/services/hub/main.py::health` | `spikes/SHARED-002/services/hub/main.py:20` |
| `GET` | `/health` | `spikes/SHARED-002/services/memory/main.py::health` | `spikes/SHARED-002/services/memory/main.py:20` |
| `POST` | `/store` | `spikes/SHARED-002/services/memory/main.py::store_memory` | `spikes/SHARED-002/services/memory/main.py:25` |
| `GET` | `/get/{tenant_id}` | `spikes/SHARED-002/services/memory/main.py::get_memory` | `spikes/SHARED-002/services/memory/main.py:34` |

### Entities with no field descriptions

First 12 entities whose fields are all undocumented. ORM-aware plugins (SQLAlchemy `Column(comment=...)`, TypeORM `@Column({ comment: ... })`, Django `help_text=...`) populate this field — empty here means the schema doesn't carry one.

| Entity | Fields | Source |
|---|---|---|
| `Settings` | 2 | `event-library/src/event_library/config.py:4` |
| `EventContext` | 20 | `event-library/src/event_library/event_service.py:24` |
| `KafkaEvent` | 25 | `event-library/src/event_library/event_service.py:58` |
| `Settings` | 7 | `spikes/HUB-001/backend/app/core/config.py:8` |
| `CorrelationIds` | 4 | `spikes/HUB-001/backend/app/schemas/events.py:10` |
| `BaseEvent` | 4 | `spikes/HUB-001/backend/app/schemas/events.py:38` |
| `Step` | 5 | `spikes/HUB-001/backend/app/schemas/plan_schema.py:8` |
| `PlanMetadata` | 4 | `spikes/HUB-001/backend/app/schemas/plan_schema.py:30` |
| `Plan` | 5 | `spikes/HUB-001/backend/app/schemas/plan_schema.py:48` |
| `JourneyStep` | 5 | `spikes/HUB-002/mcp-server/schemas.py:15` |
| `JourneyDefinition` | 4 | `spikes/HUB-002/mcp-server/schemas.py:24` |
| `CompileResponse` | 4 | `spikes/HUB-002/mcp-server/schemas.py:47` |

### Modules with no README

First 12 modules without a `README{.md,.rst,.txt}` file directly inside the module directory.

- `.github/instructions`
- `.github/workflows`
- `bruno-collection/Execution Service`
- `bruno-collection/Execution Service/environments`
- `bruno-collection/Marketplace API`
- `bruno-collection/jounery builder service`
- `db_configration`
- `docs`
- `event-library/src/event_library`
- `event-library/tests`
- `k8s`
- `migrations/seed_data/demo01`

### Public symbols with no test reference

First 12 of 915 public symbols whose short name doesn't appear in any test file's source. Searched across **70** test file(s) detected by path convention. Substring-based: a comment in a test file that mentions the symbol counts as a reference, so the real number is a lower bound on under-tested code.

| Symbol | Kind | Source |
|---|---|---|
| `db_configration/setup_database.py::load_env_file` | `function` | `db_configration/setup_database.py:29` |
| `db_configration/setup_database.py::get_db_config` | `function` | `db_configration/setup_database.py:50` |
| `db_configration/setup_database.py::check_dependencies` | `function` | `db_configration/setup_database.py:73` |
| `db_configration/setup_database.py::test_connection` | `function` | `db_configration/setup_database.py:87` |
| `db_configration/setup_database.py::create_database_if_not_exists` | `function` | `db_configration/setup_database.py:106` |
| `db_configration/setup_database.py::run_schema` | `function` | `db_configration/setup_database.py:136` |
| `db_configration/setup_database.py::load_sample_data` | `function` | `db_configration/setup_database.py:194` |
| `event-library/src/event_library/config.py::Settings` | `class` | `event-library/src/event_library/config.py:4` |
| `event-library/src/event_library/event_service.py::KafkaEvent` | `class` | `event-library/src/event_library/event_service.py:58` |
| `migrations/env.py::run_migrations_offline` | `function` | `migrations/env.py:50` |
| `migrations/env.py::run_migrations_online` | `function` | `migrations/env.py:67` |
| `migrations/versions/0001_baseline_schema.py::downgrade` | `function` | `migrations/versions/0001_baseline_schema.py:109` |

---

## Pipeline health

These are operational counters — useful for triaging a degraded run, not for measuring the codebase itself.

### Ingestion

| Signal | Count |
|---|---|
| Parsed files | 585 |
| File summaries | 585 |
| Module summaries | 110 |
| Indexable chunks in vector store (Ask coverage) | 2742 |
| File summaries that fell back to a degraded summary | 0 |
| Module summaries that fell back to a degraded summary | 0 |

### Static analysis

| Signal | Count |
|---|---|
| HTTP routes detected | 66 |
| Routes with no resolved handler | 0 |
| Entities detected | 139 |
| Entities with no extracted fields | 0 |

### Runtime behaviour

| Signal | Count |
|---|---|
| Sequence flows derived | 66 |
| Flows with zero call-edge steps | 0 |

### Diagrams

| Signal | Count |
|---|---|
| Diagrams rendered | 52 |
| Diagrams skipped (with a reason) | 16 |

**Skip reasons**

- `sequence` x 2 — no actionable hops for GET /health: all 3 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /: all 3 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /: all 4 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /: all 2 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /execution/health: all 4 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /get/{tenant_id}: all 3 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /health: all 2 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /health: all 4 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for POST /store: all 2 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for POST /v1/agents: all 6 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for POST /v1/agents/cache/invalidate: all 5 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /v1/agents/cache/stats: all 5 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for DELETE /v1/agents/{agent_id}: all 6 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for GET /v1/agents/{agent_id}: all 6 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
- `sequence` x 1 — no actionable hops for POST /v1/agents/{agent_id}/activate: all 6 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls
