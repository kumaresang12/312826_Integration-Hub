# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module defines the Pydantic request and response schemas that form the execution service's REST API contract, exposing 12 public symbols split across `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, and their corresponding response models. This module is a **leaf** in the dependency graph—zero fan-in and zero fan-out—meaning it neither imports from nor exports to any other module in the codebase. The isolation is intentional: these models serve as standalone data contracts consumed directly by API handlers, avoiding coupling to domain logic or infrastructure layers.

The public surface cleanly separates lifecycle operations (`CreateJourneyResponse`, `CancelJourneyResponse`), state queries (`JourneyStateResponse`, `JourneyPayloadResponse`), and step-level interactions (`UpdateStepOutputRequest`, `StepResultResponse`, `SendInputResponse`). With no collaborators, the module's testability and portability are maximized, though readers should note that the absence of internal dependencies means any shared validation logic or field composition must live elsewhere—likely in the API handlers themselves or a separate validation layer not visible in this view.

For the complete file listing and individual file purposes within `src/execution_service/models`, consult the Codebase Guide entry for this module.

_Domain hint: `Workflow/journey execution service API contracts`_

## Responsibility

Defines Pydantic request and response models for the execution service's REST API, providing the schema layer for journey lifecycle operations (create, update, execute, cancel), state and payload queries, step result retrieval, and input signal submission. This module is isolated in the dependency graph, serving as a standalone data contract definition consumed by API handlers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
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
| `src/execution_service/models/requests.py` | This file defines Pydantic request models for the execution service API, including operations for… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for the execution service REST API endpoints, covering journey l… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
