# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module serves as the schema boundary for the execution service's HTTP API, exporting twelve Pydantic data transfer objects that cover the full journey lifecycle: `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, `SendJourneyInputRequest`, `UpdateStepOutputRequest` on the inbound side, and corresponding response types including `JourneyStateResponse`, `JourneyPayloadResponse`, and `StepResultResponse`. With zero fan-in and zero fan-out, this module currently sits isolated in the dependency graph—no other project module imports these schemas, and the models themselves declare no intra-project dependencies. This isolation is unusual for a DTO layer and suggests either that the execution service's API handlers live outside the analyzed codebase or that the wiring between these schemas and their consumers has not yet been instrumented.

The public surface is cleanly partitioned across `requests.py` and `responses.py`, keeping request and response contracts separate. Because the module has no collaborators, navigating from here to calling code or validation logic will require stepping outside the recorded module boundaries, likely into a Flask or FastAPI router that was excluded from static analysis or resides in a different repository. For engineers onboarding to the execution service, this module offers a complete catalog of the API's data shapes but no insight into control flow or persistence logic.

Refer to the **Codebase Guide** entry for `src/execution_service/models` to see the three files—`__init__.py`, `requests.py`, and `responses.py`—that compose this schema package.

_Domain hint: `Workflow/journey execution service API schemas`_

## Responsibility

Defines the Pydantic request and response data models (API schema/DTOs) for the execution service's HTTP API, covering journey lifecycle operations such as creation, updates, execution, state and payload queries, step result reporting, cancellation, and input signaling. The module is currently isolated in the dependency graph, meaning it has no intra-project imports or importers recorded, and simply exposes schema classes intended to be consumed by the execution service's API layer.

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
| `src/execution_service/models/__init__.py` | This is an empty initialization file for the models subpackage within the execution_service modul… | — |
| `src/execution_service/models/requests.py` | Defines Pydantic request models for the execution service API, including creating/updating/execut… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for the execution service API endpoints, representing structured… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
