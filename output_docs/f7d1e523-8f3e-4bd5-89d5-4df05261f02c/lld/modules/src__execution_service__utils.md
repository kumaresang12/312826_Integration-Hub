# Module — `src/execution_service/utils` (LLD)

The `src/execution_service/utils` module sits isolated in the execution service layer, offering four validation functions—`validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, and `validated_optional_headers`—that enforce UUID and alphanumeric constraints on incoming HTTP headers. With zero fan-in and zero fan-out, this module exhibits the profile of dead code or a newly introduced utility awaiting adoption: no collaborators import from it, and it imports nothing within the project scope. The public surface is a FastAPI dependency ready to gate request handlers, yet the absence of dependents suggests either the validation logic has not been wired into the service's composition root or the module predates the codebase snapshot.

The single file inside, `validation.py`, contains all four exports and handles trace-id, transaction-id, and product-caller headers—observability primitives that typically appear at the service boundary. A module this focused should anchor middleware or route decorators; its current isolation warrants a review of whether the execution service's request flow actually consumes these validators or whether they represent incomplete plumbing. Readers investigating the service's tracing posture or debugging header propagation will want to confirm that `validated_optional_headers` is bound to inbound requests.

For the complete file manifest and per-file purpose statements, see the **Codebase Guide** entry for `src/execution_service/utils`.

_Domain hint: `Request validation / observability (tracing headers) for an execution service`_

## Responsibility

Provides HTTP header validation utilities for the execution service, specifically validating tracing and identification headers (trace-id, transaction-id, product-caller) against UUID and alphanumeric patterns. Exposes a FastAPI dependency function for validating optional request headers. The module is currently isolated in the dependency graph (no importers or imports within the project scope shown).

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers, specifically for tracing and transactio… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
