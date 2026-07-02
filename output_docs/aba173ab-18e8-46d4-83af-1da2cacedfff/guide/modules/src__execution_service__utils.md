# Module — `src/execution_service/utils`

_Domain hint: `Execution service — cross-cutting request validation and observability (tracing/caller headers)`_

## Responsibility

Provides shared utility helpers for the execution service, primarily HTTP header validation for tracing and caller identification. Exposes validators that enforce UUID formats for `trace_id`/`transaction_id` and alphanumeric format for `product_caller`, raising `HTTPException` on invalid input. Currently isolated in the module dependency graph (no fan-in or fan-out), suggesting it is either unused or consumed dynamically.

## Public surface

- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/validation.py` | Provides validation utilities for HTTP headers, specifically for tracing and caller identificatio… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
