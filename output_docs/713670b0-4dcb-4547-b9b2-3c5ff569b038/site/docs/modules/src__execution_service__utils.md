# Module — `src/execution_service/utils`

_Domain hint: `Request validation / distributed tracing infrastructure for an execution service`_

## Responsibility

Provides utility helpers for the execution service, currently focused on validating HTTP headers used for distributed tracing and request tracking (UUID-formatted trace and transaction IDs, alphanumeric product caller identifiers). Exposes a FastAPI dependency for optional header validation. The module is isolated in the dependency graph, suggesting it is a leaf utility package intended to be imported ad-hoc where header validation is needed.

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/__init__.py` | This is an empty __init__.py file that marks the utils directory as a Python package. It allows o… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers related to distributed tracing and reque… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
