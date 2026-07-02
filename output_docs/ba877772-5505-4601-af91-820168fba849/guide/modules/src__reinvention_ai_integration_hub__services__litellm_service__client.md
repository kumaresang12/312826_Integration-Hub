# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client`

_Domain hint: `LLM inference / AI model integration`_

## Responsibility

Provides a unified client facade for LiteLLM model inference within the integration hub, abstracting the choice between SDK-based and Proxy-based connectors. It exposes a single entry point that handles initialization, streaming and non-streaming completion requests, model discovery, and health checks by delegating to the appropriate underlying connector implementation.

## Public surface

- `client`
- `ConnectorType`
- `LiteLLMClient`

## Collaborators

- `connectors.sdk_connector`
- `connectors.proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This is an initialization file for the LiteLLM service client module. It acts as a public interfa… | `client` |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that abstracts connector selectio… | `ConnectorType`, `LiteLLMClient` |

---

See also: [Modules index](index.md) — every module in this run.
