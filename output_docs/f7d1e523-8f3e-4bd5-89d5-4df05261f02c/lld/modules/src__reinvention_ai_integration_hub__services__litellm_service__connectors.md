# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/connectors` module defines a two-mode integration strategy for Large Language Model inference, exposing `SDKConnector` and `ProxyConnector` as its public surface. `SDKConnector` performs direct local inference by calling the `litellm` library with per-provider API key configuration, while `ProxyConnector` delegates all operations to a remote LiteLLM Proxy Server over HTTP. Both connectors implement the same protocol—chat completion (standard and streaming), model enumeration, and health checks—giving the parent `litellm_service` a pluggable choice between SDK-mediated and proxy-mediated execution paths.

Currently this module has zero fan-in and zero fan-out, meaning no other module depends on it and it depends on no sibling modules. This isolation indicates that the connector layer is fully implemented but not yet wired into the service's composition root or consumed by higher-level orchestration logic. The module comprises three files (`__init__.py`, `proxy_connector.py`, `sdk_connector.py`) and carries no degraded symbols, suggesting a clean, self-contained implementation awaiting integration.

For a detailed file-level breakdown and per-file purpose statements, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/services/litellm_service/connectors`.

_Domain hint: `LLM/AI integration infrastructure`_

## Responsibility

Provides connector implementations for the LiteLLM service, offering two integration modes: direct SDK-based inference via `SDKConnector` (using the `litellm` library with per-provider API key configuration) and remote LiteLLM Proxy Server communication via `ProxyConnector` (using HTTP requests). Both connectors expose chat completion (standard and streaming), model listing, and health/availability operations, giving the parent litellm_service a pluggable choice between local SDK calls and proxy-mediated calls. This module is currently isolated in the dependency graph, so it is a self-contained connector layer awaiting consumers.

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
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/__init__.py` | This file serves as the package initializer for the litellm_service connectors module. It exposes… | `sdk_connector`, `proxy_connector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/proxy_connector.py` | Implements a connector class for interacting with the LiteLLM Proxy Server, providing methods for… | `ProxyConnector` |
| `src/reinvention_ai_integration_hub/services/litellm_service/connectors/sdk_connector.py` | Provides a connector class for direct SDK-based inference with various LLM providers using LiteLL… | `SDKConnector` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
