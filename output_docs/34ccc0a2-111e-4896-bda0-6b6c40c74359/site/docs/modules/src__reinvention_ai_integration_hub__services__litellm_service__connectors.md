# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

_Domain hint: `LLM/AI integration infrastructure`_

## Responsibility

Provides connector implementations for the LiteLLM service, offering two integration modes: direct SDK-based inference via `SDKConnector` (using the `litellm` library with per-provider API key configuration) and remote LiteLLM Proxy Server communication via `ProxyConnector` (using HTTP requests). Both connectors expose chat completion (standard and streaming), model listing, and health/availability operations, giving the parent litellm_service a pluggable choice between local SDK calls and proxy-mediated calls. This module is currently isolated in the dependency graph, so it is a self-contained connector layer awaiting consumers.

## Public surface

- `SDKConnector`
- `ProxyConnector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the litellm_service connectors module. It exposes… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | Implements a connector class for interacting with the LiteLLM Proxy Server, providing methods for… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides a connector class for direct SDK-based inference with various LLM providers using LiteLL… | `SDKConnector` |

---

See also: [Modules index](index.md) — every module in this run.
