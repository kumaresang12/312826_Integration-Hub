# Module — `src/execution_service/utils` (LLD)

The `src/execution_service/utils` module carries responsibility for HTTP header validation tied to request tracing and transaction metadata. Its public surface exports four FastAPI-compatible dependency functions—`validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, and `validated_optional_headers`—all enforcing UUID or alphanumeric patterns on inbound headers. The substrate reveals zero fan-in and zero fan-out, marking this as a leaf module with no registered internal consumers; the isolation suggests either the validators are awaiting integration into route handlers elsewhere in the execution service, or the dependency graph has not yet captured their usage sites.

With no collaborators and no dependent modules, the coupling surface is minimal by design. The aggregated `validated_optional_headers` function composes the three individual validators, offering a single injection point for routes that require all tracing metadata at once. This composition pattern keeps the public surface compact while allowing granular opt-in at the call site. The lack of degraded files and the focused scope—two files, one of which is `validation.py`—reinforce the module's narrow utility mandate.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `src/execution_service/utils`.

_Domain hint: `Request tracing / API infrastructure for an execution service`_

## Responsibility

Provides shared utility helpers for the execution service, currently focused on HTTP header validation. It exposes FastAPI-compatible validators for tracing metadata (`trace-id`, `transaction-id`, `product-caller`) using UUID and alphanumeric pattern checks, and aggregates them into a single dependency function for optional request headers. The module is isolated in the dependency graph, indicating it is a leaf utility package with no current internal consumers registered.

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
| `src/execution_service/utils/__init__.py` | This file serves as an API version marker for the v1 endpoints. It is an empty initialization mod… | — |
| `src/execution_service/utils/validation.py` | This file provides validation utilities for HTTP headers, specifically for tracing and transactio… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
