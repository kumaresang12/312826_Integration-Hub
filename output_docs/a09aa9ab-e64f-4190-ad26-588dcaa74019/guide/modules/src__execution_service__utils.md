# Module — `src/execution_service/utils`

_Domain hint: `Request/observability header validation for an execution service API`_

## Responsibility

Provides shared utility helpers for the `execution_service`, currently focused on validating HTTP tracing and transaction-related headers (trace-id, transaction-id, product-caller) for incoming FastAPI requests. The module is isolated in the dependency graph, exposing helpers that callers within the service can import ad hoc rather than being wired into a broader import chain.

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/validation.py` | Provides validation utilities for HTTP headers, specifically for tracing and transaction identifi… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
