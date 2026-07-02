# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/connectors` module provides two distinct connector implementations for interfacing with LiteLLM: `SDKConnector` for direct in-process model inference and `ProxyConnector` for HTTP-based proxy server communication. Both expose a unified protocol covering completions, streaming, model listing, and health checks, allowing upstream services to swap between local and remote inference modes without changing their call sites. The module's public surface—`ProxyConnector`, `SDKConnector`, `sdk_connector`, and `proxy_connector`—is cleanly exported via the package initializer, establishing a stable integration boundary for clients that need to route LLM requests through either path.

Currently this module exhibits zero fan-in and zero fan-out, meaning no other module in the system imports from it and it imports from no sibling modules. This isolation signals that the connectors are self-contained and ready for consumption but not yet wired into the broader service layer. Once a higher-level orchestrator or facade adopts these connectors, fan-in will reflect the dependency flow and clarify whether both modes are in active use or one is provisioned for future flexibility.

For the three files implementing these concerns—including `proxy_connector.py` and `sdk_connector.py`—consult the **Codebase Guide** entry for this module, which enumerates each file's purpose and internal structure.

_Domain hint: `LLM/AI model integration and inference routing`_

## Responsibility

Provides connector implementations for interfacing with LiteLLM in two distinct modes: direct SDK-based invocation and HTTP-based proxy server communication. Exposes a unified entry point via the package initializer, enabling upstream services to choose between in-process model inference (`SDKConnector`) or remote proxy-mediated inference (`ProxyConnector`) for completions, streaming, model listing, and health checks. This module is currently isolated in the dependency graph, indicating it acts as a self-contained integration layer awaiting consumption.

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
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the connectors module within the LiteLLM service.… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | This file provides a connector class that interfaces with a LiteLLM Proxy Server, enabling model… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides a connector class for direct SDK-based model inference using LiteLLM, managing API keys… | `SDKConnector` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
