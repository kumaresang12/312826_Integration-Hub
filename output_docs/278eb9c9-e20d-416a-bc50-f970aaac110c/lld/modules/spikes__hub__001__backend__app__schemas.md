# Module — `spikes/HUB-001/backend/app/schemas` (LLD)

The `spikes/HUB-001/backend/app/schemas` module serves as the shared contract layer for structured messaging and API boundaries across the backend, defining Pydantic models for both execution plans and event-driven observability. It exports seven symbols—`Plan`, `Step`, `PlanMetadata` for representing serializable execution plans, and `BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds` for tracking lifecycle events with tenant/workflow/trace correlation—aggregated through the package `__init__` into a unified import surface. The module spans three files: `plan_schema.py` for execution structures suitable for Kafka or HTTP transport, `events.py` for journey and step lifecycle events (started, completed, failed), and the aggregating `__init__.py`.

Currently this module shows zero fan-in and zero fan-out, meaning no tracked collaborators depend on it and it depends on nothing within the analyzed codebase. This isolation is typical of a contract-definition layer early in a spike or before consumers are wired, but it also means the module's role as a shared schema package is not yet reflected in the dependency graph. Readers should expect this to become a high-fan-in module once service layers, Kafka producers, and API routers begin importing these schemas.

For the complete file listing and per-file responsibility breakdown, see the Codebase Guide entry for `spikes/HUB-001/backend/app/schemas`.

_Domain hint: `Workflow/journey orchestration with plan execution and event-driven observability`_

## Responsibility

Defines Pydantic data models used across the backend for structured messaging and API contracts. Contains two schema families: execution plan representations (`Plan`, `Step`, `PlanMetadata`) suitable for JSON serialization over Kafka or HTTP, and event-driven lifecycle schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) that track journey/step started, completed, and failed events with correlation IDs for cross-tenant/workflow/trace observability. The package `__init__` aggregates these submodules into a single import surface. Currently isolated in the dependency graph, meaning consumers are not tracked here but this module is intended as a shared contract layer.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 7 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
