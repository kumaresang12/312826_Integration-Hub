# Module — `src/execution_service/utils`

_Domain hint: `Request tracing / API infrastructure for an execution service`_

## Responsibility

Provides shared utility helpers for the execution service, currently focused on HTTP header validation. It exposes FastAPI-compatible validators for tracing metadata (`trace-id`, `transaction-id`, `product-caller`) using UUID and alphanumeric pattern checks, and aggregates them into a single dependency function for optional request headers. The module is isolated in the dependency graph, indicating it is a leaf utility package with no current internal consumers registered.

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers, specifically for tracing and transactio… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
