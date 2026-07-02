# Module — `spikes/HUB-001/backend/app/schemas` (LLD)

The `spikes/HUB-001/backend/app/schemas` module serves as a pure data‑definition layer, exporting seven Pydantic models (`Plan`, `Step`, `PlanMetadata`, `BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) that formalize the contract between Kafka message producers, API endpoints, and distributed tracing components. With zero fan‑in and zero fan‑out, this module occupies a leaf position in the dependency graph—no other modules depend on it directly according to the current substrate snapshot, and it introduces no outbound coupling to sibling modules. The public surface aggregates through `__init__.py`, offering centralized import access to schemas defined in `plan_schema.py` and `events.py`.

This isolation is architecturally significant: the absence of dependents suggests that either the module is freshly scaffolded and not yet wired into consumer logic, or that consumers import these schemas via a re‑exporting facade elsewhere in the codebase. The split between plan schemas and event schemas reflects two distinct concerns—execution orchestration structures versus lifecycle telemetry—yet both cohabit a single module, coupling their evolution. A reader integrating new journey phases or step types will modify these models and should verify that downstream Kafka consumers and API handlers remain aligned with the updated shapes.

For the complete file listing and per‑file purpose statements within `spikes/HUB-001/backend/app/schemas`, consult the Codebase Guide entry for this module.

_Domain hint: `Workflow orchestration / plan execution and event tracing`_

## Responsibility

Defines and centralizes Pydantic schema models for the backend application, providing validated data structures for execution plans (`Plan`, `Step`, `PlanMetadata`) used in Kafka messaging and API interactions, as well as event tracking schemas (`BaseEvent`, `JourneyEvent`, `StepEvent`, `CorrelationIds`) for distributed tracing of journey and step lifecycle events. The package `__init__.py` aggregates these exports for centralized import access.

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
| `spikes/HUB-001/backend/app/schemas/__init__.py` | This file serves as the schemas package entry point for the backend application. It aggregates an… | — |
| `spikes/HUB-001/backend/app/schemas/events.py` | This file defines Pydantic schema models for event tracking and distributed tracing in workflows,… | `CorrelationIds`, `BaseEvent`, `JourneyEvent`, … (+1) |
| `spikes/HUB-001/backend/app/schemas/plan_schema.py` | Defines Pydantic schema models for representing execution plans, including Step, PlanMetadata, an… | `Step`, `PlanMetadata`, `Plan` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__001__backend__app__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
