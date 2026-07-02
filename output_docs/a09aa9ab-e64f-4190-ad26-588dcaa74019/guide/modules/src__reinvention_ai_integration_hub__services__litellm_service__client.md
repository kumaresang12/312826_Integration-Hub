# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client`

_Domain hint: `AI/LLM integration and model inference orchestration`_

## Responsibility

Provides a unified LiteLLM client facade that abstracts model inference operations behind a single interface, dynamically routing requests to either an SDK-based or Proxy-based connector. Supports completion, streaming, model listing, and health-check operations while allowing runtime switching between connector types. The module appears isolated in the dependency graph (no declared fan-in/fan-out), suggesting it is a standalone integration surface intended to be composed by higher-level services not yet wired in.

## Public surface

- `LiteLLMClient`
- `ConnectorType`

## Collaborators

- `connectors.sdk_connector`
- `connectors.proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the LiteLLM client module. It exposes the client… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that can route requests to either… | `ConnectorType`, `LiteLLMClient` |

---

See also: [Modules index](index.md) — every module in this run.
