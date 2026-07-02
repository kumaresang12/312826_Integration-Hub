# Module — `src/execution_service/utils` (LLD)

The `src/execution_service/utils` module provides shared validation helpers for HTTP headers related to tracing and caller identification within the execution service. Its public surface exposes four validators: `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, and `validated_optional_headers`, each enforcing format constraints (UUID for trace/transaction IDs, alphanumeric for product caller) and raising `HTTPException` when input is malformed. This centralized validation logic ensures consistent observability metadata across service endpoints.

Notably, the module sits in complete isolation within the static dependency graph, exhibiting zero fan-in and zero fan-out. No other module imports these validators through conventional Python `import` statements, suggesting the functions are either consumed via dynamic lookup, invoked through a plugin or framework hook, or remain genuinely unused technical debt. This coupling gap makes it difficult to trace callers statically and complicates impact analysis when modifying validation rules.

For the eight files that constitute this module and their individual purposes, see the **Codebase Guide** entry for `src/execution_service/utils`.

_Domain hint: `Execution service — cross-cutting request validation and observability (tracing/caller headers)`_

## Responsibility

Provides shared utility helpers for the execution service, primarily HTTP header validation for tracing and caller identification. Exposes validators that enforce UUID formats for `trace_id`/`transaction_id` and alphanumeric format for `product_caller`, raising `HTTPException` on invalid input. Currently isolated in the module dependency graph (no fan-in or fan-out), suggesting it is either unused or consumed dynamically.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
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
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/__init__.py` | Documentation file for spike HUB-006, likely describing an experimental feature, investigation, o… | — |
| `src/execution_service/utils/validation.py` | Provides validation utilities for HTTP headers, specifically for tracing and caller identificatio… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
