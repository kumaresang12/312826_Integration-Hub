# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/client` module serves as the client-layer facade for LiteLLM inference operations, exposing a unified `LiteLLMClient` that abstracts connection-mode selection via `ConnectorType` and delegates completion, streaming, model listing, and health checks to one of two collaborators: `connectors.sdk_connector` or `connectors.proxy_connector`. The public surface is deliberately narrow—two exports—signaling a clean separation between the client interface and the underlying transport concerns. Both files in the module are well-formed, with `client.py` implementing the facade logic and `__init__.py` re-exporting it for ergonomic imports.

The dependency graph reveals zero fan-in and zero fan-out, meaning no other module currently depends on `LiteLLMClient` and this module depends on no other modules (only the two connector siblings). This isolation is architecturally significant: the client is a self-contained leaf intended to be wired into higher-level service orchestration that has not yet materialized in the codebase. Reviewers should expect that once the LiteLLM service layer is composed, this module will gain fan-in from a coordinator or request handler, establishing it as a reusable client abstraction across multiple invocation paths.

For a complete file-level breakdown of `client.py` and `__init__.py`, including per-file responsibilities and cross-references, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services/litellm_service/client`.

_Domain hint: `LLM inference / AI model integration`_

## Responsibility

Provides the client-layer entry point for the LiteLLM service, exposing a unified `LiteLLMClient` that abstracts over SDK and Proxy connection modes (selected via `ConnectorType`) and routes completion, streaming, model listing, and health check operations to the appropriate underlying connector. The package `__init__` re-exports the client for convenient import. This module appears isolated in the dependency graph, suggesting it is a self-contained client facade intended to be consumed by higher-level LiteLLM service orchestration code not yet wired in.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `LiteLLMClient`
- `ConnectorType`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the LiteLLM service client module. It acts as a r… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that supports both SDK and Proxy… | `ConnectorType`, `LiteLLMClient` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
