# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client`

_Domain hint: `LLM (Large Language Model) inference integration / AI service abstraction layer`_

## Responsibility

Provides a unified client facade for LiteLLM model inference, abstracting over multiple connector backends (SDK-based or Proxy-based) via a `ConnectorType` enum and delegating completion, streaming, and model availability operations to the appropriate underlying connector. The `client/__init__.py` re-exports the client for convenient access from the parent `litellm_service` package. The module is currently isolated in the dependency graph (no recorded fan-in or fan-out to other internal modules).

## Public surface

- `LiteLLMClient`
- `ConnectorType`

## Collaborators

- `connectors.sdk_connector`
- `connectors.proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the LiteLLM service client module. It acts as a s… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface (LiteLLMClient) for LiteLLM model inference that abstracts co… | `ConnectorType`, `LiteLLMClient` |

---

See also: [Modules index](index.md) — every module in this run.
