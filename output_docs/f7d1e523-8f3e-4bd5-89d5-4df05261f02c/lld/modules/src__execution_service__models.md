# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module defines the complete Pydantic schema surface for the execution service's REST API, exporting twelve request and response types across two files. These include `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, and corresponding response models like `JourneyStateResponse` and `StepResultResponse`. The module has zero fan-in and zero fan-out within the recorded dependency graph, indicating it functions as a pure data-contract layer with no collaborators or dependents visible at the module level—route handlers or service logic that import these schemas likely reside outside the analysed scope or are file-level dependencies not surfaced here.

This isolation is both a strength and a documentation gap: the public surface is well-defined and cohesive, covering the full lifecycle of journey execution (create, update, execute, cancel, send input, retrieve state and payload, update step outputs), yet the absence of recorded dependents makes it impossible to trace which handlers actually consume these schemas without consulting the Codebase Guide. The schema names suggest a coarse-grained API: operations are grouped around journeys and steps rather than fine-grained domain events, which may simplify client integration but couples the contract tightly to the execution service's internal state model.

For file-level details and the full list of schema definitions within `requests.py` and `responses.py`, refer to the **Codebase Guide** entry for `src/execution_service/models`.

_Domain hint: `workflow/journey execution API contracts`_

## Responsibility

Defines the Pydantic request and response schemas for the execution service's REST API, providing typed data contracts for operations such as creating, updating, executing, and canceling journeys, sending input signals, retrieving journey state and payloads, and updating step outputs. This module is isolated in the dependency graph, serving as a standalone schema layer likely imported by API route handlers.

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
| `src/execution_service/models/requests.py` | Defines Pydantic request models for the execution service API, including schemas for creating, up… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for all execution service API endpoints, including journey creat… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
