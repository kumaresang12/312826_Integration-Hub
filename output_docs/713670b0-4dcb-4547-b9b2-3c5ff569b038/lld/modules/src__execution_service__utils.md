# Module — `src/execution_service/utils` (LLD)

The `src/execution_service/utils` module provides header-validation utilities for distributed tracing and request tracking, exposing four functions—`validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, and `validated_optional_headers`—that enforce UUID and alphanumeric constraints on incoming HTTP headers. With zero fan-in and zero fan-out, this module stands completely isolated in the dependency graph, a classic leaf utility package intended for ad-hoc import wherever the execution service needs to parse and validate trace metadata. The isolation means engineers can reason about it in complete independence from the rest of the system, though it also signals that no other module has yet adopted its helpers; the public surface may be underutilized or positioned for future consumption.

The entire implementation lives in `validation.py`, alongside an empty `__init__.py` that marks the directory as a package. Because no dependent modules appear in the substrate, adopters will need to search call-sites manually to understand where these validators are actually invoked. The `validated_optional_headers` symbol suggests a FastAPI dependency pattern, hinting at middleware or route-decorator usage that the static graph does not yet capture.

For the two files comprising this module and their individual purposes, see the **Codebase Guide** entry for `src/execution_service/utils`.

_Domain hint: `Request validation / distributed tracing infrastructure for an execution service`_

## Responsibility

Provides utility helpers for the execution service, currently focused on validating HTTP headers used for distributed tracing and request tracking (UUID-formatted trace and transaction IDs, alphanumeric product caller identifiers). Exposes a FastAPI dependency for optional header validation. The module is isolated in the dependency graph, suggesting it is a leaf utility package intended to be imported ad-hoc where header validation is needed.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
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
| `src/execution_service/utils/__init__.py` | This is an empty __init__.py file that marks the utils directory as a Python package. It allows o… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers related to distributed tracing and reque… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
