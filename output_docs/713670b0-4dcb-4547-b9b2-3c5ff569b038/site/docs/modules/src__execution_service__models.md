# Module — `src/execution_service/models`

_Domain hint: `Workflow/journey execution service API contracts`_

## Responsibility

Defines the Pydantic data models (request and response schemas) used by the execution_service API layer for journey lifecycle operations such as creation, updates, execution, cancellation, state/payload retrieval, step output updates, and input handling. This module is isolated in the dependency graph and serves purely as a schema definition package with no internal collaborators.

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
| `src/execution_service/models/__init__.py` | This is an empty package initializer file that marks the models directory as a Python package wit… | — |
| `src/execution_service/models/requests.py` | This file defines Pydantic request models for the execution service API, including requests for c… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | This file defines Pydantic response models for the execution service API, covering journey lifecy… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
