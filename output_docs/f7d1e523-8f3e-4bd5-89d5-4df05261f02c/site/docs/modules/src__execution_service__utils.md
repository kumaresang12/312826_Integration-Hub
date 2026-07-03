# Module — `src/execution_service/utils`

_Domain hint: `Request validation / observability (tracing headers) for an execution service`_

## Responsibility

Provides HTTP header validation utilities for the execution service, specifically validating tracing and identification headers (trace-id, transaction-id, product-caller) against UUID and alphanumeric patterns. Exposes a FastAPI dependency function for validating optional request headers. The module is currently isolated in the dependency graph (no importers or imports within the project scope shown).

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

See also: [Modules index](index.md) — every module in this run.
