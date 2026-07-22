# Module — `src/execution_service/utils`

_Domain hint: `Request/header validation and observability (tracing) support for an execution service API`_

## Responsibility

Provides shared utility helpers for the execution service, primarily header validation for HTTP requests. It exposes validators for tracing and transaction identifiers (UUIDs and alphanumeric patterns) and a FastAPI dependency for validating optional request headers such as trace-id, transaction-id, and product-caller. The package's `__init__.py` also acts as an API version marker for v1 endpoints. The module is currently isolated in the dependency graph with no direct fan-in or fan-out.

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers, specifically for tracing and transactio… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
