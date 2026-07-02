# Module — `src/execution_service/utils`

_Domain hint: `HTTP request validation and observability/tracing support within an execution service`_

## Responsibility

Provides shared utility functions for the execution_service, currently focused on validating optional HTTP tracing headers (trace_id, transaction_id, product_caller) via UUID and alphanumeric pattern checks. Exposes a FastAPI dependency (`validated_optional_headers`) that request handlers can use to inject validated header values. The module is currently isolated with no intra-project fan-in or fan-out per the dependency graph.

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/__init__.py` | This is an initialization file for the utils package within the execution_service module. It serv… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for optional HTTP headers, specifically for tracing-relat… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
