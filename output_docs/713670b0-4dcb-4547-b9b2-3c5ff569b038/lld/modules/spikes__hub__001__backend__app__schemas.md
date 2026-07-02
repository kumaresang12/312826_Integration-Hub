# Module — `spikes/HUB-001/backend/app/schemas` (LLD)

The `spikes/HUB-001/backend/app/schemas` module establishes a centralized contract layer for Pydantic data models that govern execution plans and event structures throughout the backend. Its responsibility spans plan primitives—`Step`, `PlanMetadata`, and `Plan`—used in Kafka messaging and API exchanges, alongside event schemas like `BaseEvent`, `JourneyEvent`, and `StepEvent` that enable journey lifecycle tracking and distributed tracing through `CorrelationIds`. With a public surface of seven exported symbols across three files (`__init__.py`, `events.py`, `plan_schema.py`), this module presents a clean contract interface for consumption by orchestrators, producers, and consumers.

Currently, the module exhibits zero fan-in and zero fan-out, meaning no other modules in the analysed codebase yet import from or depend upon these schemas. This isolation suggests the module was authored as a foundational building block ahead of integration—a sensible pattern for contract-first design, but it also leaves the schemas untested in the dependency graph. Readers evaluating the architecture should anticipate that future modules (`controllers`, `services`, or Kafka adapters) will establish fan-in edges once the schemas become live, at which point this module will anchor the data contract for cross-component interactions.

For a complete file inventory and per-file purpose statements within `spikes/HUB-001/backend/app/schemas`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Workflow/journey orchestration and execution planning`_

## Responsibility

Defines and centralizes Pydantic data schemas for the backend, covering execution plan structures (steps, metadata, full plans) used for Kafka messaging and API contracts, as well as event schemas for journey/step lifecycle tracking and distributed tracing via correlation IDs. Currently isolated in the module graph, it serves as a standalone contract layer intended to be consumed by other backend modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 7 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
