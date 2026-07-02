# Module — `src/execution_service/models`

_Domain hint: `Workflow/journey execution service API schemas`_

## Responsibility

Defines the Pydantic request and response data models (API schema/DTOs) for the execution service's HTTP API, covering journey lifecycle operations such as creation, updates, execution, state and payload queries, step result reporting, cancellation, and input signaling. The module is currently isolated in the dependency graph, meaning it has no intra-project imports or importers recorded, and simply exposes schema classes intended to be consumed by the execution service's API layer.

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

See also: [Modules index](index.md) — every module in this run.
