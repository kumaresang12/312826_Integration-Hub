# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module defines the Pydantic request and response schemas that form the wire-level API contract for the execution service, spanning journey lifecycle operations (create, update, execute, cancel), human-in-the-loop input submission, and step output handling. Its public surface exports twelve symbols—`CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, `SendJourneyInputRequest`, `UpdateStepOutputRequest`, `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, `JourneyPayloadResponse`, `StepResultResponse`, `CancelJourneyResponse`, and `SendInputResponse`—providing the shape of data flowing across service boundaries. With zero fan-in and zero fan-out, this module operates as a pure schema layer, isolated in the dependency graph and explicitly decoupled from internal logic or framework machinery.

The absence of collaborators or dependent modules marks `src/execution_service/models` as a leaf module in the architectural sense: no other module imports from it within the analyzed codebase, suggesting the API handlers that consume these schemas either reside outside the analyzed scope or import them dynamically. This isolation means changes to the contract—field additions, validation rule tightening—propagate solely through the external API surface rather than cascading through internal layers. The two files, `requests.py` and `responses.py`, cleanly partition inbound and outbound payloads, reinforcing a unidirectional data-flow convention at the schema boundary.

For the complete file listing and per-file purposes within `src/execution_service/models`, consult the corresponding Codebase Guide entry for this module.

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
| `src/execution_service/models/requests.py` | Defines Pydantic request models for the execution service API, including creating/updating/execut… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for the execution service API endpoints, representing structured… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
