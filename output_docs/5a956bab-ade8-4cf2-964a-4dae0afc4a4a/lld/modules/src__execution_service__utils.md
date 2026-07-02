# Module — `src/execution_service/utils` (LLD)

The module at `src/execution_service/utils` provides shared utility helpers for the execution service, currently focused on validating HTTP tracing and transaction-related headers (trace-id, transaction-id, product-caller) for incoming FastAPI requests. Its public surface exposes four validators: `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, and `validated_optional_headers`. The module sits in complete isolation within the dependency graph—zero fan-in, zero fan-out—indicating that callers import these helpers ad hoc rather than through a structured layering boundary.

This isolation pattern is typical for leaf utility modules, though it does mean the module has no formal dependents recorded in the import graph. The absence of collaborators or dependency modules suggests these validators operate on standard library types or FastAPI primitives without reaching into other execution service components. The module contains eight files, all non-degraded, suggesting it remains well-maintained despite its peripheral position in the architecture.

For the complete file manifest and per-file responsibilities within `src/execution_service/utils`, see the corresponding entry in the Codebase Guide, which enumerates all eight files and their individual purposes in supporting request observability and header validation.

_Domain hint: `Request/observability header validation for an execution service API`_

## Responsibility

Provides shared utility helpers for the `execution_service`, currently focused on validating HTTP tracing and transaction-related headers (trace-id, transaction-id, product-caller) for incoming FastAPI requests. The module is isolated in the dependency graph, exposing helpers that callers within the service can import ad hoc rather than being wired into a broader import chain.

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
| `src/execution_service/utils/__init__.py` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `src/execution_service/utils/__init__.py` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `src/execution_service/utils/__init__.py` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `src/execution_service/utils/__init__.py` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `src/execution_service/utils/__init__.py` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `src/execution_service/utils/__init__.py` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `src/execution_service/utils/__init__.py` | This is a README document for spike HUB-006, likely describing an experimental feature, investiga… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers used in tracing and transaction tracking… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
