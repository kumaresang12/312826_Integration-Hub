# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/connectors` module provides two concrete transport strategies for LiteLLM interaction: `ProxyConnector` routes completion requests over HTTP to a remote LiteLLM Proxy Server with authentication and health-check capabilities, while `SDKConnector` invokes the LiteLLM SDK directly in-process for local inference across providers like OpenAI, Anthropic, and Cohere. Both implementations expose the same streaming and non-streaming completion interface, allowing higher-level service code to swap transports without protocol changes. The module's public surface consists of four exported symbols—the two connector classes and their corresponding lowercase factory names—published via `__init__.py` for consumption by dependent layers.

Despite this well-defined abstraction, the substrate reveals zero fan-in and zero fan-out: no other module currently imports from `connectors`, and `connectors` itself declares no internal dependencies on sibling or parent modules. This isolation suggests the connectors are either freshly authored awaiting integration, or the dependency scanner missed import edges that runtime composition will establish. A service orchestrator or request router should eventually depend on this module to instantiate the appropriate connector based on deployment configuration, but that relationship is not yet visible in the static graph.

For the three constituent files and their individual responsibilities, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/services/litellm_service/connectors`, which enumerates `__init__.py`, `proxy_connector.py`, and `sdk_connector.py` in detail.

_Domain hint: `LLM integration / AI service connectivity`_

## Responsibility

Provides connector implementations for interacting with LiteLLM services through two distinct transport mechanisms: `ProxyConnector` for HTTP-based communication with a LiteLLM Proxy Server (handling completion requests, model listing, and health checks with authentication) and `SDKConnector` for direct in-process model inference via the LiteLLM SDK across multiple LLM providers (OpenAI, Anthropic, Cohere, etc.). Both connectors support streaming and non-streaming completion flows. The module is currently isolated in the dependency graph, exposing its connectors at the package level for other components to consume.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
