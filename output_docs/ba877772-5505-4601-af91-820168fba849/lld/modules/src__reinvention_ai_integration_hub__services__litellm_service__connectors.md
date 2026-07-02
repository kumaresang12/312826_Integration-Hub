# Module — `src/reinvention_ai_integration_hub/services/litellm_service/connectors` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/connectors` module encapsulates the dual-mode integration strategy for LiteLLM, exposing both `SDKConnector` for direct in-process inference and `ProxyConnector` for remote HTTP-based interaction with a LiteLLM Proxy Server. This design allows the parent `litellm_service` to remain agnostic to deployment topology—whether models are invoked locally via the SDK or delegated to a separate proxy—while maintaining a uniform interface for completions, streaming, model listing, and health checks. The public surface of four symbols (`SDKConnector`, `ProxyConnector`, `sdk_connector`, `proxy_connector`) cleanly delineates the two connector implementations and their factory entry points.

Currently, this module exhibits zero fan-in and zero fan-out, indicating it is not yet consumed by any other module in the codebase nor does it depend on sibling modules outside its own directory. This isolation suggests either that integration with the broader service layer is pending, or that the connectors are invoked dynamically at runtime without static import edges captured in the current snapshot. The absence of dependencies on other modules reinforces its role as a self-contained integration layer, though the lack of dependents raises a question about where instantiation and configuration occur.

For a detailed enumeration of the three implementation files—including `sdk_connector.py`, `proxy_connector.py`, and the package initializer—consult the Codebase Guide entry for this module, which provides file-level summaries and cross-references to the symbols they define.

_Domain hint: `LLM integration / model inference gateway`_

## Responsibility

Provides connector implementations for interfacing with LiteLLM in two modes: direct SDK-based access (`SDKConnector`) for in-process model inference, and HTTP-based access (`ProxyConnector`) for communicating with a remote LiteLLM Proxy Server. Both connectors expose a consistent surface for completions, streaming completions, model listing, and health checks, enabling the parent `litellm_service` to abstract over deployment topology. This module is currently isolated in the dependency graph and acts as a self-contained integration layer.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__connectors.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
