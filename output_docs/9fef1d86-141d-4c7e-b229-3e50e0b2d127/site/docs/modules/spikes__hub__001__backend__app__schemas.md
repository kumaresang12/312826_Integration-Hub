# Module — `spikes/HUB-001/backend/app/schemas`

_Domain hint: `Workflow/plan orchestration with event-driven tracing`_

## Responsibility

Defines the Pydantic data models used across the application for validation and serialization. It provides two schema families: `plan_schema` for hierarchical plan structures (steps, metadata, plans) and `events` for workflow event tracking with distributed-tracing correlation IDs. The package `__init__` re-exports these to offer a unified schema import surface. The graph block reports this module as isolated, so no other analyzed modules currently import from it within the captured graph.

## Public surface

- `Step`
- `PlanMetadata`
- `Plan`
- `CorrelationIds`
- `BaseEvent`
- `JourneyEvent`
- `StepEvent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/schemas/__init__.py` | This file serves as the package initializer for the schemas module, consolidating and re-exportin… | — |
| `spikes/HUB-001/backend/app/schemas/events.py` | Defines Pydantic schema models for event tracking in a workflow system, including base event stru… | `CorrelationIds`, `BaseEvent`, `JourneyEvent`, … (+1) |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py` | Defines Pydantic schema models for representing plans, including Step, PlanMetadata, and Plan cla… | `Step`, `PlanMetadata`, `Plan` |

---

See also: [Modules index](index.md) — every module in this run.
