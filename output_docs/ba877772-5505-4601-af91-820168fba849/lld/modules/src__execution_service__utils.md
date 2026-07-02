# Module — `src/execution_service/utils` (LLD)

The `src/execution_service/utils` module provides shared validation helpers for request-level tracing and transaction headers. Its public surface exports four symbols—`validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, and `validated_optional_headers`—all defined in `validation.py`. These functions enforce UUID formatting for trace and transaction IDs and alphanumeric constraints on product caller identifiers, with `validated_optional_headers` composing them into a FastAPI dependency suitable for optional-header flows.

The substrate reveals zero fan-in and zero fan-out, meaning no other modules currently import from this module, and it imports nothing from the rest of the codebase. While this isolation keeps the utility layer decoupled, it also raises the question of whether these validators are being consumed at all or remain preparatory scaffolding. If the execution service API does rely on these validators, the lack of recorded dependents suggests either a gap in the dependency graph or that the consumption happens through indirect means not captured in the analysis.

For the two files that implement this module and further detail on their internal structure, consult the **Codebase Guide** entry for `src/execution_service/utils`.

_Domain hint: `Request tracing / header validation for an execution service API`_

## Responsibility

Provides shared utility helpers for the execution_service, currently focused on request-level validation. It exposes validators for tracing/transaction HTTP headers (UUID-formatted trace and transaction IDs, alphanumeric product caller identifiers) and a FastAPI dependency that composes these into an optional-header validation flow. The module is currently isolated in the dependency graph (no internal fan-in or fan-out recorded).

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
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
| `src/execution_service/utils/__init__.py` | This is an empty initialization file for the utils package within the execution_service module. I… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers used in tracing and transaction tracking… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
