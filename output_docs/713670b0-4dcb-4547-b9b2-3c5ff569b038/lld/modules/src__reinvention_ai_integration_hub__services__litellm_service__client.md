# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/client` module serves as a unified facade for LiteLLM model inference, abstracting over multiple connector backends through a `ConnectorType` enum that selects between SDK-based and proxy-based execution paths. The public surface comprises `LiteLLMClient` and `ConnectorType`, with the client delegating completion, streaming, and model availability operations to the appropriate collaborator—either `connectors.sdk_connector` or `connectors.proxy_connector`. The `__init__.py` re-exports the client for convenient access from the parent `litellm_service` package, positioning this module as the stable interface through which callers interact with LLM inference capabilities.

Currently, the module exhibits zero fan-in and zero fan-out to other internal modules in the recorded dependency graph, indicating it is either a newly introduced component or an isolated abstraction awaiting integration with higher-level orchestration layers. This isolation suggests that `LiteLLMClient` is not yet consumed by sibling services or exposed through a composition root, which may complicate efforts to trace how model inference requests flow into the system from external entrypoints. The absence of dependent modules also implies that any changes to the public surface can be made without immediate downstream impact, though the lack of internal callers may warrant scrutiny during onboarding to confirm the module's intended role in the broader architecture.

For a complete file listing and per-file purpose statements, refer to the Codebase Guide entry for `src/reinvention_ai_integration_hub/services/litellm_service/client`.

_Domain hint: `LLM (Large Language Model) inference integration / AI service abstraction layer`_

## Responsibility

Provides a unified client facade for LiteLLM model inference, abstracting over multiple connector backends (SDK-based or Proxy-based) via a `ConnectorType` enum and delegating completion, streaming, and model availability operations to the appropriate underlying connector. The `client/__init__.py` re-exports the client for convenient access from the parent `litellm_service` package. The module is currently isolated in the dependency graph (no recorded fan-in or fan-out to other internal modules).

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
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This file serves as the package initializer for the LiteLLM service client module. It acts as a s… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface (LiteLLMClient) for LiteLLM model inference that abstracts co… | `ConnectorType`, `LiteLLMClient` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
