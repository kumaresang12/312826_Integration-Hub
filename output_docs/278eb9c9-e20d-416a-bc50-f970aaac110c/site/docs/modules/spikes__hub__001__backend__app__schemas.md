# Module — `spikes/HUB-001/backend/app/schemas`

_Domain hint: `Workflow/journey orchestration with plan execution and event-driven observability`_

## Responsibility

Defines Pydantic data models used across the backend for structured messaging and API contracts. Contains two schema families: execution plan representations (`Plan`, `Step`, `PlanMetadata`) suitable for JSON serialization over Kafka or HTTP, and event-driven lifecycle schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) that track journey/step started, completed, and failed events with correlation IDs for cross-tenant/workflow/trace observability. The package `__init__` aggregates these submodules into a single import surface. Currently isolated in the dependency graph, meaning consumers are not tracked here but this module is intended as a shared contract layer.

## Public surface

- `Plan`
- `Step`
- `PlanMetadata`
- `BaseEvent`
- `JourneyEvent`
- `StepEvent`
- `CorrelationIds`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/schemas/__init__.py` | This file serves as the initialization module for the app.schemas package, aggregating schema def… | — |
| `spikes/HUB-001/backend/app/schemas/events.py` | Defines Pydantic schemas for an event-driven system that tracks journey and step lifecycle events… | `CorrelationIds`, `BaseEvent`, `JourneyEvent`, … (+1) |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py` | Defines Pydantic schemas for representing execution plans with structured steps and metadata. Pro… | `Step`, `PlanMetadata`, `Plan` |

---

See also: [Modules index](index.md) — every module in this run.
