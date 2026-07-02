# Module — `src/execution_service/utils`

_Domain hint: `HTTP request validation / observability header handling for an execution service`_

## Responsibility

Provides shared utility helpers for the execution service, currently focused on validating HTTP request headers (trace-id, transaction-id, product-caller) via UUID and alphanumeric pattern checks. Exposes a FastAPI dependency (`validated_optional_headers`) for injecting validated optional headers into route handlers. The module is currently isolated in the dependency graph, indicating it is a leaf utility package with no internal collaborators.

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/__init__.py` | This is an empty package initializer file that marks the utils directory as a Python package, all… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers, specifically for tracing and transactio… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
