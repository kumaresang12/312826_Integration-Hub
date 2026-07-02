# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/connectors` module encapsulates two interchangeable transport strategies for LiteLLM inference: `ProxyConnector` routes requests through a remote LiteLLM Proxy Server via HTTP, while `SDKConnector` invokes the `litellm` library in-process. This design isolates the choice of integration method from downstream consumers, allowing the parent `litellm_service` to swap connectors without rippling changes through higher layers. Both connectors expose a common public surface—`ProxyConnector` and `SDKConnector`—suggesting either an implicit protocol or a shared base type that enforces method parity across chat completions, streaming, model enumeration, and health probes.

With zero fan-in and zero fan-out recorded, this module appears to be a newly introduced or currently dormant leaf component. The absence of dependent modules indicates that no other parts of the codebase currently import these connectors, while the lack of collaborators suggests the implementations either rely on standard library primitives or defer external SDK and HTTP client dependencies to runtime imports not yet visible in the static dependency graph. This isolation is architecturally sound for a pluggable adapter layer, but the zero fan-in raises a question: if no module consumes `ProxyConnector` or `SDKConnector` today, the integration point may still be under construction or the wiring resides in a non-Python configuration layer.

For file-level details—including the package initializer that re-exports both connectors and the individual `proxy_connector.py` and `sdk_connector.py` implementations—consult the Codebase Guide entry for this module.

_Domain hint: `AI/LLM integration and model inference orchestration`_

## Responsibility

This module provides connector implementations for interfacing with LiteLLM through two distinct integration methods: a proxy-based HTTP connector (`ProxyConnector`) that communicates with a LiteLLM Proxy Server for chat completions, streaming, model listing, and health checks; and an SDK-based connector (`SDKConnector`) that performs direct in-process model inference using the `litellm` library. It serves as an isolated abstraction layer offering interchangeable transport mechanisms for downstream LiteLLM service consumers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
