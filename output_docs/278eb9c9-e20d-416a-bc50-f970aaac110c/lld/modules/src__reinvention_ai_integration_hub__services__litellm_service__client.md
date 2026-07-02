# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/client` module serves as the facade for all LiteLLM model inference operations, exposing a single `LiteLLMClient` class that abstracts the choice between SDK-based and Proxy-based execution strategies. At initialization, the caller selects a `ConnectorType` that determines whether requests route through `connectors.sdk_connector` or `connectors.proxy_connector`, encapsulating the backend implementation detail behind a stable public surface. This design consolidates completion, streaming, model listing, and health check operations into one interface, preventing upstream callers from coupling directly to connector specifics.

With zero fan-in and zero fan-out at the module level, `client` occupies an isolated position in the dependency graph—no other modules currently import it, and it declares no cross-module dependencies beyond the connector collaborators. The public surface consists of `LiteLLMClient`, `ConnectorType`, and the `client` symbol itself, comprising the entirety of what external code should consume. This minimal surface simplifies testing and future migration if the connector selection logic needs to evolve, though the lack of dependents suggests either early development or that instantiation happens outside captured module boundaries.

For file-level details, including the package entry point in `__init__.py` and the routing logic in `client.py`, consult the **Codebase Guide** entry for this module, which enumerates the two implementation files and their individual responsibilities.

_Domain hint: `AI/LLM model integration and inference orchestration`_

## Responsibility

Provides the top-level client abstraction for the LiteLLM service, exposing a unified interface (`LiteLLMClient`) that routes model inference requests — including completion, streaming, model listing, and health checks — to either an SDK-based or Proxy-based connector implementation selected via `ConnectorType`. The module acts as the facade over the underlying connector layer for LiteLLM interactions.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `LiteLLMClient`
- `ConnectorType`
- `client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package entry point for the LiteLLM client module. It exposes the client… | `client` |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | This file provides a unified client interface for LiteLLM model inference, routing requests to ei… | `ConnectorType`, `LiteLLMClient` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
