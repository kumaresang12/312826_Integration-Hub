# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/client` module owns the unified facade for LiteLLM model inference, exposing `LiteLLMClient` and `ConnectorType` as its public surface. Its core responsibility is to abstract the choice between SDK-based and Proxy-based connectors (`connectors.sdk_connector`, `connectors.proxy_connector`) behind a single interface that supports completion, streaming, model listing, and health checks. This design allows runtime connector switching without forcing callers to understand the underlying transport strategy.

The module shows zero fan-in and zero fan-out in the dependency graph, indicating that no other modules currently import `LiteLLMClient` and this module does not directly import from sibling packages—it relies only on its two collaborator connectors. This isolation suggests the client is a staged integration surface awaiting composition by higher-level orchestration or service layers. The absence of dependent modules means any consumers are either not yet committed to the dependency graph or remain outside the analyzed module set, which could complicate discoverability during onboarding.

Both files in the module are healthy; `client.py` implements the routing logic while `__init__.py` lifts the public symbols to package level. For the full file inventory and line-level purpose statements, consult the **Codebase Guide** entry for this module.

_Domain hint: `AI/LLM integration and model inference orchestration`_

## Responsibility

Provides a unified LiteLLM client facade that abstracts model inference operations behind a single interface, dynamically routing requests to either an SDK-based or Proxy-based connector. Supports completion, streaming, model listing, and health-check operations while allowing runtime switching between connector types. The module appears isolated in the dependency graph (no declared fan-in/fan-out), suggesting it is a standalone integration surface intended to be composed by higher-level services not yet wired in.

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
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the LiteLLM client module. It exposes the client… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that can route requests to either… | `ConnectorType`, `LiteLLMClient` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
