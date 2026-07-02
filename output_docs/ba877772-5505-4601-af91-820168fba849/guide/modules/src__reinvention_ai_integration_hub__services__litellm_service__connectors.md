# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors`

_Domain hint: `LLM integration / model inference gateway`_

## Responsibility

Provides connector implementations for interfacing with LiteLLM in two modes: direct SDK-based access (`SDKConnector`) for in-process model inference, and HTTP-based access (`ProxyConnector`) for communicating with a remote LiteLLM Proxy Server. Both connectors expose a consistent surface for completions, streaming completions, model listing, and health checks, enabling the parent `litellm_service` to abstract over deployment topology. This module is currently isolated in the dependency graph and acts as a self-contained integration layer.

## Public surface

- `SDKConnector`
- `ProxyConnector`
- `sdk_connector`
- `proxy_connector`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the connectors module within the litellm_service.… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | This file implements a connector class for interfacing with a LiteLLM Proxy Server, providing met… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides an SDK-based connector for LiteLLM that handles direct model inference operations includ… | `SDKConnector` |

---

See also: [Modules index](index.md) — every module in this run.
