# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module defines twelve Pydantic request and response schemas that form the data contracts for the execution service's journey lifecycle API. Spanning `CreateJourneyRequest`, `ExecuteJourneyRequest`, `SendJourneyInputRequest`, and their corresponding response counterparts like `JourneyStateResponse` and `StepResultResponse`, this module serves as a standalone schema definition layer with no graph-level dependencies—neither fan-in from dependent modules nor fan-out to collaborators. This isolation makes it a leaf module in the strictest sense: consumers import these schemas to type their API handlers, but the module itself remains decoupled from business logic, persistence, or orchestration concerns.

The public surface of twelve exported symbols is split cleanly between `requests.py` and `responses.py`, covering create, update, execute, cancel operations alongside human-in-the-loop input handling and step output updates. Zero collaborators and zero dependents in the substrate indicate that while these contracts are intended for use by execution service API handlers, the current snapshot captures no active import relationships—potentially reflecting early development, lazy loading patterns, or a missing dependency scan in dynamic invocation paths.

For the complete file listing and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/execution_service/models`.

_Domain hint: `Workflow/journey execution API contracts`_

## Responsibility

Defines the Pydantic request and response schemas for the execution service's journey lifecycle API. This module centralizes the data contracts used for creating, updating, executing, and cancelling journeys, as well as handling human-in-the-loop inputs and step output updates. As an isolated module with no graph-level dependencies, it acts as a standalone schema definition layer intended for use by execution service API handlers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 12 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `CreateJourneyRequest`
- `UpdateJourneyRequest`
- `ExecuteJourneyRequest`
- `SendJourneyInputRequest`
- `UpdateStepOutputRequest`
- `CreateJourneyResponse`
- `UpdateJourneyResponse`
- `JourneyStateResponse`
- `JourneyPayloadResponse`
- `StepResultResponse`
- `CancelJourneyResponse`
- `SendInputResponse`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/models/__init__.py` | This is an empty initialization file for the execution_service.models package. It serves to mark… | — |
| `src/execution_service/models/requests.py` | This file defines Pydantic request models for journey lifecycle operations in the execution servi… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for the execution service API endpoints, providing standardized… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
