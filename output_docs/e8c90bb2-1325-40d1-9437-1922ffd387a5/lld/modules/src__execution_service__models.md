# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module defines the Pydantic request and response schemas for the execution service's REST API, exposing twelve public symbols that span journey lifecycle operations: `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, `SendJourneyInputRequest`, `UpdateStepOutputRequest`, and their corresponding response counterparts including `JourneyStateResponse`, `JourneyPayloadResponse`, and `StepResultResponse`. These schemas establish typed validation boundaries for journey creation, execution state queries, payload retrieval, step result reporting, cancellation, and input signaling. The module currently exhibits zero fan-in and zero fan-out, indicating it is not yet imported by any other modules within the codebase—an unusual state for a schema layer that suggests either the API handlers lie outside the analyzed surface or integration remains incomplete.

This isolation positions `src/execution_service/models` as a leaf module in the dependency graph, functioning as a standalone data contract definition layer awaiting consumption by HTTP handlers or service orchestrators. The public surface is cleanly divided across `requests.py` and `responses.py`, enforcing separation between inbound and outbound API contracts. For a schema module intended as a composition root for type-safe API boundaries, the absence of dependents merits attention during integration planning—engineers onboarding should verify whether the execution service's HTTP layer imports these models or whether the fan-in remains artificially suppressed by module boundary decisions.

For file-level detail and the purpose of `__init__.py`, `requests.py`, and `responses.py`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Workflow/journey execution service API schemas`_

## Responsibility

Defines the Pydantic request and response schemas for the execution service's REST API. This module centralizes the data contracts used for journey lifecycle operations — creation, updates, execution, state queries, payload retrieval, step result reporting, cancellation, and input signaling — providing typed validation boundaries for the execution service's HTTP layer. The module is currently isolated in the dependency graph, indicating it functions as a standalone schema definition layer intended to be imported by API handlers.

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
| `src/execution_service/models/__init__.py` | This is an initialization file for the models subpackage within the execution_service module. It… | — |
| `src/execution_service/models/requests.py` | Defines Pydantic request models for the execution service API, including schemas for creating, up… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | Defines Pydantic response models for all execution service API endpoints, including journey creat… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
