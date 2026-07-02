# Module — `spikes/HUB-001/backend/app/schemas` (LLD)

The `spikes/HUB-001/backend/app/schemas` module serves as the centralized schema registry for the backend application, exposing seven Pydantic models through its public surface: `CorrelationIds`, `BaseEvent`, `JourneyEvent`, `StepEvent`, `Step`, `PlanMetadata`, and `Plan`. It carries responsibility for defining typed contracts around two orthogonal concerns—event-driven journey lifecycle tracking (started/completed/failed states with correlation metadata) and Kafka-ready plan representations (steps, metadata, validation rules). The `__init__.py` aggregates exports from `events.py` and `plan_schema.py`, offering a single import point for consumers across the application.

Notably, this module exhibits zero fan-in and zero fan-out: no other modules depend on it, and it declares no collaborators of its own. This isolation is atypical for a schema module in an event-driven architecture, suggesting either that the spike is incomplete or that consumers have not yet been wired to import these schemas. In a mature codebase, you would expect handlers, producers, or service layers to depend on `JourneyEvent` and `Plan` for message serialization and deserialization.

For the complete file manifest and individual file purposes within this module, consult the **Codebase Guide** entry for `spikes/HUB-001/backend/app/schemas`.

_Domain hint: `Workflow/journey orchestration with event-driven plan execution (likely Kafka-based messaging)`_

## Responsibility

Defines and centralizes Pydantic data schemas for the backend application, providing typed models for two core concerns: workflow/journey event tracking (with correlation IDs and lifecycle factory methods for started/completed/failed states) and Kafka-ready plan representations (steps, metadata, and full plans with validation). The `__init__.py` aggregates these into a single import surface for the rest of the application.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 7 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
