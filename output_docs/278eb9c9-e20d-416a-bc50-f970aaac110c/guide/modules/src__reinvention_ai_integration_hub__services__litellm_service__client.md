# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client`

_Domain hint: `AI/LLM model integration and inference orchestration`_

## Responsibility

Provides the top-level client abstraction for the LiteLLM service, exposing a unified interface (`LiteLLMClient`) that routes model inference requests — including completion, streaming, model listing, and health checks — to either an SDK-based or Proxy-based connector implementation selected via `ConnectorType`. The module acts as the facade over the underlying connector layer for LiteLLM interactions.

## Public surface

- `LiteLLMClient`
- `ConnectorType`
- `client`

## Collaborators

- `connectors.sdk_connector`
- `connectors.proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package entry point for the LiteLLM client module. It exposes the client… | `client` |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | This file provides a unified client interface for LiteLLM model inference, routing requests to ei… | `ConnectorType`, `LiteLLMClient` |

---

See also: [Modules index](index.md) — every module in this run.
