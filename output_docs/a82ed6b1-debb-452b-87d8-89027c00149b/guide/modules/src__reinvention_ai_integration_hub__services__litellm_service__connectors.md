# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

_Domain hint: `LLM integration / AI service connectivity`_

## Responsibility

Provides connector implementations for interacting with LiteLLM services through two distinct transport mechanisms: `ProxyConnector` for HTTP-based communication with a LiteLLM Proxy Server (handling completion requests, model listing, and health checks with authentication) and `SDKConnector` for direct in-process model inference via the LiteLLM SDK across multiple LLM providers (OpenAI, Anthropic, Cohere, etc.). Both connectors support streaming and non-streaming completion flows. The module is currently isolated in the dependency graph, exposing its connectors at the package level for other components to consume.

## Public surface

- `ProxyConnector`
- `SDKConnector`
- `sdk_connector`
- `proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the connectors module, which provides different c… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | Provides a connector class for communicating with a LiteLLM Proxy Server, supporting completion r… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides an SDK-based connector for direct model inference using LiteLLM, supporting multiple LLM… | `SDKConnector` |

---

See also: [Modules index](index.md) — every module in this run.
