# Module — `spikes/HUB-001/backend/app/schemas`

_Domain hint: `Workflow/journey orchestration with event-driven plan execution (likely Kafka-based messaging)`_

## Responsibility

Defines and centralizes Pydantic data schemas for the backend application, providing typed models for two core concerns: workflow/journey event tracking (with correlation IDs and lifecycle factory methods for started/completed/failed states) and Kafka-ready plan representations (steps, metadata, and full plans with validation). The `__init__.py` aggregates these into a single import surface for the rest of the application.

## Public surface

- `CorrelationIds`
- `BaseEvent`
- `JourneyEvent`
- `StepEvent`
- `Step`
- `PlanMetadata`
- `Plan`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-001/backend/app/schemas/__init__.py` | This file serves as the package initializer for the schemas module, aggregating and re-exporting… | — |
| `spikes/HUB-001/backend/app/schemas/events.py` | Defines Pydantic schemas for event tracking in a journey/workflow system, providing base event st… | `CorrelationIds`, `BaseEvent`, `JourneyEvent`, … (+1) |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py` | This file defines Pydantic schemas for representing plans in a Kafka-ready format. It includes mo… | `Step`, `PlanMetadata`, `Plan` |

---

See also: [Modules index](index.md) — every module in this run.
