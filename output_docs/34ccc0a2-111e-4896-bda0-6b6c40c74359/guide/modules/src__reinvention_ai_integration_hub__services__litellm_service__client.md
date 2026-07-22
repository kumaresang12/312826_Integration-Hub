# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client`

_Domain hint: `LLM inference / AI model integration`_

## Responsibility

Provides a unified client facade for LiteLLM model inference within the integration hub, exposing a single entry point that can route requests through either an SDK-based or proxy-based connector. Supports completion, streaming, model discovery, and runtime connector switching. Currently isolated in the dependency graph (no intra-project fan-in or fan-out), so it operates as a standalone client module intended to be consumed by higher-level services.

## Public surface

- `LiteLLMClient`
- `ConnectorType`

## Collaborators

- `connectors.sdk_connector`
- `connectors.proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the litellm_service client module. It re-exports… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that can route requests to either… | `ConnectorType`, `LiteLLMClient` |

---

See also: [Modules index](index.md) — every module in this run.
