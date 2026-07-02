# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

_Domain hint: `LLM integration / AI model inference connectivity`_

## Responsibility

Provides connector implementations for the LiteLLM service, offering two interchangeable strategies for interacting with LLM providers: direct SDK-based inference via `SDKConnector` and remote proxy-server-based inference via `ProxyConnector`. Both connectors support synchronous and streaming completions across multiple LLM providers, with the proxy variant additionally exposing model listing and health checks. This module is isolated in the dependency graph and acts as a self-contained abstraction layer for LiteLLM connectivity choices.

## Public surface

- `SDKConnector`
- `ProxyConnector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the connectors module within the litellm_service.… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | This file provides a connector class for interacting with the LiteLLM Proxy Server, enabling mode… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides direct SDK-based model inference using LiteLLM without a proxy server, handling both str… | `SDKConnector` |

---

See also: [Modules index](index.md) — every module in this run.
