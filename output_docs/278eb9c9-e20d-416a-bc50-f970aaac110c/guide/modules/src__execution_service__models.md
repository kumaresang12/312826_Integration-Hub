# Module — `src/execution_service/models`

_Domain hint: `Workflow/journey execution API contracts`_

## Responsibility

Defines the Pydantic request and response schemas for the execution service's journey lifecycle API. This module centralizes the data contracts used for creating, updating, executing, and cancelling journeys, as well as handling human-in-the-loop inputs and step output updates. As an isolated module with no graph-level dependencies, it acts as a standalone schema definition layer intended for use by execution service API handlers.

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

See also: [Modules index](index.md) — every module in this run.
