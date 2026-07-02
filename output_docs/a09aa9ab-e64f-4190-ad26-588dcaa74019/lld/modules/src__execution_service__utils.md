# Module — `src/execution_service/utils` (LLD)

The `src/execution_service/utils` module serves as a leaf utility package for the execution service, exposing four validation helpers—`validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, and `validated_optional_headers`—that enforce header contract conformance for incoming FastAPI requests. With zero fan-in and zero fan-out, this module sits completely isolated in the dependency graph, indicating it neither depends on other modules nor has any known callers importing its public surface. This isolation suggests either recent extraction, ad hoc consumption patterns where callers import directly without architectural wiring, or that the validators are intended for on-demand use rather than compositional integration.

The public surface focuses narrowly on observability and tracing concerns: validating trace identifiers, transaction identifiers, and product-caller headers that track request lineage across service boundaries. The absence of collaborators means these validators operate without coupling to domain logic or shared infrastructure abstractions, likely relying only on standard library primitives or FastAPI framework types. The module contains eight files, none marked degraded, which implies reasonable internal structure despite the lack of external integration points visible in the dependency graph.

For a complete file inventory and per-file purpose statements within `src/execution_service/utils`, consult the corresponding **Codebase Guide** entry for this module, which enumerates all eight files and their roles in supporting header validation logic.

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
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/__init__.py` | This is a README file for spike HUB-006, likely documenting an experimental investigation or proo… | — |
| `src/execution_service/utils/validation.py` | Provides validation utilities for HTTP headers, specifically for tracing and transaction identifi… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
