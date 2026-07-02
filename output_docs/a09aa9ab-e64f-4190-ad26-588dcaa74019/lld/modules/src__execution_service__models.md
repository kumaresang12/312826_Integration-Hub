# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module defines the wire-level API contract for the execution service, exporting twelve Pydantic schemas that span journey lifecycle operations, human-in-the-loop input submission, and state retrieval. The public surface splits cleanly between request models (`CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, `SendJourneyInputRequest`, `UpdateStepOutputRequest`) and response models (`CreateJourneyResponse`, `JourneyStateResponse`, `StepResultResponse`, `CancelJourneyResponse`, `SendInputResponse`), establishing the serialization boundary that downstream API route handlers will bind to. The two files—`requests.py` and `responses.py`—encode the schema definitions without introducing domain logic or persistence concerns.

This module exhibits zero fan-in and zero fan-out, meaning no other module depends on it and it depends on no internal collaborators, isolating it as a pure schema layer. That isolation suggests either the module is newly introduced and not yet integrated, or the route handlers import these schemas dynamically in a way the static dependency graph does not capture. Architects reviewing this design should verify that the intended consumers—likely the FastAPI route definitions in a separate presentation layer—are indeed referencing these schemas, and that the lack of coupling is deliberate rather than a sign of orphaned contract definitions.

For the file-level breakdown of `requests.py` and `responses.py`, consult the Codebase Guide entry for `src/execution_service/models`.

_Domain hint: `Workflow/journey execution service API contracts`_

## Responsibility

Defines the Pydantic request and response schemas that constitute the wire-level API contract for the execution service. Covers journey lifecycle operations (create, update, execute, cancel), human-in-the-loop input submission, journey state/payload retrieval, and step output updates/results. This module is isolated in the dependency graph, serving as a standalone schema layer intended to be consumed by API route handlers.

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
| `src/execution_service/models/requests.py` | Defines Pydantic request models for the execution service API, covering journey creation, updates… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for the execution service API, covering journey lifecycle operat… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
