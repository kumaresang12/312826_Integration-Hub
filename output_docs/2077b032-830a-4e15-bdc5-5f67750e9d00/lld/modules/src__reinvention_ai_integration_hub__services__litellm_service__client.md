# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/client` module delivers a unified facade for LiteLLM model inference, exposing `LiteLLMClient` and `ConnectorType` as its public surface. The client routes completion and streaming requests through either `connectors.sdk_connector` or `connectors.proxy_connector`, enabling runtime selection between SDK-native and HTTP proxy execution paths. This design centralizes connector orchestration while keeping the inference interface stable for upstream callers.

Despite its clean internal composition, the module exhibits zero fan-in and zero fan-out within the project dependency graph—no other module in `reinvention_ai_integration_hub` currently imports `LiteLLMClient` or depends on this client's capabilities. This isolation suggests the module is either awaiting integration with higher-level orchestration layers or exists as a pilot implementation not yet wired into the broader service topology. The lack of dependent modules means the client's behavior remains untested in a real consumption scenario, which increases the risk that its interface may need revision once upstream services begin calling it.

Both files in the module—`client.py` and `__init__.py`—remain non-degraded, and the connector collaborators reside outside the current module boundary. For the complete file manifest and individual file purposes, consult the **Codebase Guide** entry for this module, which enumerates all two constituent files and their inline documentation.

_Domain hint: `LLM inference / AI model integration`_

## Responsibility

Provides a unified client facade for LiteLLM model inference within the integration hub, exposing a single entry point that can route requests through either an SDK-based or proxy-based connector. Supports completion, streaming, model discovery, and runtime connector switching. Currently isolated in the dependency graph (no intra-project fan-in or fan-out), so it operates as a standalone client module intended to be consumed by higher-level services.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `LiteLLMClient`
- `ConnectorType`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the litellm_service client module. It re-exports… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that can route requests to either… | `ConnectorType`, `LiteLLMClient` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
