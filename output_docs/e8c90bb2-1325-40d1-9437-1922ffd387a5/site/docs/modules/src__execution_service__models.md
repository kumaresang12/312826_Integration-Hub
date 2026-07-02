# Module — `src/execution_service/models`

_Domain hint: `Workflow/journey execution service API schemas`_

## Responsibility

Defines the Pydantic request and response schemas for the execution service's REST API. This module centralizes the data contracts used for journey lifecycle operations — creation, updates, execution, state queries, payload retrieval, step result reporting, cancellation, and input signaling — providing typed validation boundaries for the execution service's HTTP layer. The module is currently isolated in the dependency graph, indicating it functions as a standalone schema definition layer intended to be imported by API handlers.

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
| `src/execution_service/models/__init__.py` | This is an initialization file for the models subpackage within the execution_service module. It… | — |
| `src/execution_service/models/requests.py` | Defines Pydantic request models for the execution service API, including schemas for creating, up… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for all execution service API endpoints, including journey creat… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
