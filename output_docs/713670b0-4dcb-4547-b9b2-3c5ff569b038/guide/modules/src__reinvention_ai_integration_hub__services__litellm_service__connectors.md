# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

_Domain hint: `LLM/AI model integration and inference routing`_

## Responsibility

Provides connector implementations for interfacing with LiteLLM in two distinct modes: direct SDK-based invocation and HTTP-based proxy server communication. Exposes a unified entry point via the package initializer, enabling upstream services to choose between in-process model inference (`SDKConnector`) or remote proxy-mediated inference (`ProxyConnector`) for completions, streaming, model listing, and health checks. This module is currently isolated in the dependency graph, indicating it acts as a self-contained integration layer awaiting consumption.

## Public surface

- `ProxyConnector`
- `SDKConnector`
- `sdk_connector`
- `proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the connectors module within the LiteLLM service.… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | This file provides a connector class that interfaces with a LiteLLM Proxy Server, enabling model… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides a connector class for direct SDK-based model inference using LiteLLM, managing API keys… | `SDKConnector` |

---

See also: [Modules index](index.md) — every module in this run.
