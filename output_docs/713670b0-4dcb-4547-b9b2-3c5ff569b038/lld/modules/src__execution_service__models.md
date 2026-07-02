# Module — `src/execution_service/models` (LLD)

The `src/execution_service/models` module defines twelve Pydantic schemas—`CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, `SendJourneyInputRequest`, `UpdateStepOutputRequest`, `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, `JourneyPayloadResponse`, `StepResultResponse`, `CancelJourneyResponse`, and `SendInputResponse`—that constitute the contract surface for the execution service API. This module is a pure leaf module with zero fan-in and zero fan-out; it exports only data classes and has no collaborators, making it an isolated schema definition package that the API layer will depend on to marshal requests and responses for journey lifecycle operations.

Because the substrate shows no dependency or dependent modules, the public surface remains unused within the analyzed slice of the codebase, though the domain hint and exported symbol names strongly suggest it will anchor the API layer once integrated. The absence of collaborators and side-effect surface keeps the module straightforward for onboarding—reviewers will find request models in `requests.py` and response models in `responses.py`, with no layering concerns or coupling to navigate. For the complete file listing and per-file purpose statements, consult the Codebase Guide entry for `src/execution_service/models`.

_Domain hint: `Workflow/journey execution service API contracts`_

## Responsibility

Defines the Pydantic data models (request and response schemas) used by the execution_service API layer for journey lifecycle operations such as creation, updates, execution, cancellation, state/payload retrieval, step output updates, and input handling. This module is isolated in the dependency graph and serves purely as a schema definition package with no internal collaborators.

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
| `src/execution_service/models/__init__.py` | This is an empty package initializer file that marks the models directory as a Python package wit… | — |
| `src/execution_service/models/requests.py` | This file defines Pydantic request models for the execution service API, including requests for c… | `CreateJourneyRequest`, `UpdateJourneyRequest`, `ExecuteJourneyRequest`, … (+2) |
| `src/execution_service/models/responses.py` | This file defines Pydantic response models for the execution service API, covering journey lifecy… | `CreateJourneyResponse`, `UpdateJourneyResponse`, `JourneyStateResponse`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
