# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client`

_Domain hint: `LLM inference / AI model integration`_

## Responsibility

Provides the client-layer entry point for the LiteLLM service, exposing a unified `LiteLLMClient` that abstracts over SDK and Proxy connection modes (selected via `ConnectorType`) and routes completion, streaming, model listing, and health check operations to the appropriate underlying connector. The package `__init__` re-exports the client for convenient import. This module appears isolated in the dependency graph, suggesting it is a self-contained client facade intended to be consumed by higher-level LiteLLM service orchestration code not yet wired in.

## Public surface

- `LiteLLMClient`
- `ConnectorType`

## Collaborators

- `connectors.sdk_connector`
- `connectors.proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the LiteLLM service client module. It acts as a r… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that supports both SDK and Proxy… | `ConnectorType`, `LiteLLMClient` |

---

See also: [Modules index](index.md) — every module in this run.
