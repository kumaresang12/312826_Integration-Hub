# Module — `src/execution_service/models`

_Domain hint: `Workflow/journey execution service API contracts`_

## Responsibility

Defines the Pydantic request and response schemas that constitute the wire-level API contract for the execution service. Covers journey lifecycle operations (create, update, execute, cancel), human-in-the-loop input submission, journey state/payload retrieval, and step output updates/results. This module is isolated in the dependency graph, serving as a standalone schema layer intended to be consumed by API route handlers.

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
| `src/execution_service/models/requests.py` | Defines Pydantic request models for the execution service API, covering journey creation, updates… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for the execution service API, covering journey lifecycle operat… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
