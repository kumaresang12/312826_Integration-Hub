# Module — `spikes/HUB-001/backend/app/schemas`

_Domain hint: `Workflow orchestration / plan execution and event tracing`_

## Responsibility

Defines and centralizes Pydantic schema models for the backend application, providing validated data structures for execution plans (`Plan`, `Step`, `PlanMetadata`) used in Kafka messaging and API interactions, as well as event tracking schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) for distributed tracing of journey and step lifecycle events. The package `__init__.py` aggregates these exports for centralized import access.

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
| `spikes/HUB-001/backend/app/schemas/__init__.py` | This file serves as the schemas package entry point for the backend application. It aggregates an… | — |
| `spikes/HUB-001/backend/app/schemas/events.py` | This file defines Pydantic schema models for event tracking and distributed tracing in workflows,… | `CorrelationIds`, `BaseEvent`, `JourneyEvent`, … (+1) |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py` | Defines Pydantic schema models for representing execution plans, including Step, PlanMetadata, an… | `Step`, `PlanMetadata`, `Plan` |

---

See also: [Modules index](index.md) — every module in this run.
