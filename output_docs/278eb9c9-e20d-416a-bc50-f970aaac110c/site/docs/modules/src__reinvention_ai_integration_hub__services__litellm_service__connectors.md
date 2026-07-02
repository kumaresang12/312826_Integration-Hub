# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

_Domain hint: `AI/LLM integration and model inference orchestration`_

## Responsibility

This module provides connector implementations for interfacing with LiteLLM through two distinct integration methods: a proxy-based HTTP connector (`ProxyConnector`) that communicates with a LiteLLM Proxy Server for chat completions, streaming, model listing, and health checks; and an SDK-based connector (`SDKConnector`) that performs direct in-process model inference using the `litellm` library. It serves as an isolated abstraction layer offering interchangeable transport mechanisms for downstream LiteLLM service consumers.

## Public surface

- `ProxyConnector`
- `SDKConnector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the litellm_service connectors module. It aggrega… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | This file implements a connector class for integrating with LiteLLM Proxy Server, providing metho… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides a connector class for direct SDK-based model inference using LiteLLM, handling API key c… | `SDKConnector` |

---

See also: [Modules index](index.md) — every module in this run.
