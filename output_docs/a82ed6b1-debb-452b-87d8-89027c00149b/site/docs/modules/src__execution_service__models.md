# Module — `src/execution_service/models`

_Domain hint: `Workflow/journey execution service API contracts`_

## Responsibility

Defines Pydantic request and response models for the execution service's REST API, providing the schema layer for journey lifecycle operations (create, update, execute, cancel), state and payload queries, step result retrieval, and input signal submission. This module is isolated in the dependency graph, serving as a standalone data contract definition consumed by API handlers.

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

See also: [Modules index](index.md) — every module in this run.
