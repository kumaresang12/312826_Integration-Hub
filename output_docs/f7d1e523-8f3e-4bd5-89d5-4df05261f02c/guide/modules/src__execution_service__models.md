# Module — `src/execution_service/models`

_Domain hint: `workflow/journey execution API contracts`_

## Responsibility

Defines the Pydantic request and response schemas for the execution service's REST API, providing typed data contracts for operations such as creating, updating, executing, and canceling journeys, sending input signals, retrieving journey state and payloads, and updating step outputs. This module is isolated in the dependency graph, serving as a standalone schema layer likely imported by API route handlers.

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

See also: [Modules index](index.md) — every module in this run.
