# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/connectors` module encapsulates two interchangeable strategies for connecting to LLM providers: `SDKConnector` for direct SDK-based inference and `ProxyConnector` for routing requests through a remote LiteLLM Proxy Server. Both implementations support synchronous and streaming completions, but the proxy variant extends this surface with model listing and health-check capabilities, trading simplicity for operational observability. The module's responsibility centers on isolating connectivity decisions—whether to invoke provider SDKs in-process or delegate to a separately managed proxy—so that higher-level service code can remain agnostic to the transport layer.

Notably, this module exhibits zero fan-in and zero fan-out, with no collaborators or dependents recorded in the dependency graph. This isolation suggests the connectors are either instantiated dynamically (via configuration or factory logic not visible here) or that the upstream `litellm_service` parent module has not yet been integrated into the broader system. The absence of coupling makes the module straightforward to reason about in isolation but raises questions about how `SDKConnector` and `ProxyConnector` are discovered and wired at runtime.

For a detailed enumeration of the three files composing this module—including `proxy_connector.py`, `sdk_connector.py`, and the package initializer—consult the Codebase Guide entry for this same directory path.

_Domain hint: `LLM integration / AI model inference connectivity`_

## Responsibility

Provides connector implementations for the LiteLLM service, offering two interchangeable strategies for interacting with LLM providers: direct SDK-based inference via `SDKConnector` and remote proxy-server-based inference via `ProxyConnector`. Both connectors support synchronous and streaming completions across multiple LLM providers, with the proxy variant additionally exposing model listing and health checks. This module is isolated in the dependency graph and acts as a self-contained abstraction layer for LiteLLM connectivity choices.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
