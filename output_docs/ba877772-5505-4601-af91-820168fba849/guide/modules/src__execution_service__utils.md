# Module — `src/execution_service/utils`

_Domain hint: `Request tracing / header validation for an execution service API`_

## Responsibility

Provides shared utility helpers for the execution_service, currently focused on request-level validation. It exposes validators for tracing/transaction HTTP headers (UUID-formatted trace and transaction IDs, alphanumeric product caller identifiers) and a FastAPI dependency that composes these into an optional-header validation flow. The module is currently isolated in the dependency graph (no internal fan-in or fan-out recorded).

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

See also: [Modules index](index.md) — every module in this run.
