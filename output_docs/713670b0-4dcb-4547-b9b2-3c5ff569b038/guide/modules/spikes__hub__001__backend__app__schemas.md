# Module — `spikes/HUB-001/backend/app/schemas`

_Domain hint: `Workflow/journey orchestration and execution planning`_

## Responsibility

Defines and centralizes Pydantic data schemas for the backend, covering execution plan structures (steps, metadata, full plans) used for Kafka messaging and API contracts, as well as event schemas for journey/step lifecycle tracking and distributed tracing via correlation IDs. Currently isolated in the module graph, it serves as a standalone contract layer intended to be consumed by other backend modules.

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
| `spikes/HUB-001/backend/app/schemas/__init__.py` | This is an initialization file for the schemas package that aggregates and re-exports schema defi… | `plan_schema`, `events` |
| `spikes/HUB-001/backend/app/schemas/events.py` | Defines Pydantic schemas for event tracking and observability in a journey/workflow system. Provi… | `CorrelationIds`, `BaseEvent`, `JourneyEvent`, … (+1) |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py` | Defines Pydantic schemas for representing execution plans, including individual steps, plan metad… | `Step`, `PlanMetadata`, `Plan` |

---

See also: [Modules index](index.md) — every module in this run.
