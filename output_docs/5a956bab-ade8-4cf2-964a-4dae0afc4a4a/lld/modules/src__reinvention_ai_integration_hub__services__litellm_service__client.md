# Module — `src/reinvention_ai_integration_hub/services/litellm_service/client` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service/client` module serves as the composition root for LiteLLM inference requests, offering a single `LiteLLMClient` facade that delegates to either `connectors.sdk_connector` or `connectors.proxy_connector` based on the `ConnectorType` chosen at initialization. This design isolates downstream consumers from the coupling between SDK and Proxy transport mechanisms, ensuring that streaming completions, model listing, and health checks flow through a uniform public surface regardless of the underlying connector strategy. The module exposes three symbols—`client`, `ConnectorType`, and `LiteLLMClient`—giving callers precisely what they need to instantiate and invoke the client without leaking connector internals.

Despite zero fan-in and zero fan-out at the module dependency level, the collaborator list confirms runtime composition with both connector implementations, meaning this module is a leaf in the architectural graph but a junction in the call graph. The absence of degraded files and the focused two-file structure (`__init__.py` and `client.py`) suggest deliberate encapsulation: configuration and dispatch logic stay confined, while the connectors themselves remain siblings rather than dependencies. For onboarding engineers, this pattern clarifies that extending transport options requires adding a new connector and updating the factory logic in `client.py`, not refactoring the client's public contract.

For the file-level breakdown and implementation notes for this module, consult the Codebase Guide entry at `src/reinvention_ai_integration_hub/services/litellm_service/client`.

_Domain hint: `LLM inference / AI model integration`_

## Responsibility

Provides a unified client facade for LiteLLM model inference within the integration hub, abstracting the choice between SDK-based and Proxy-based connectors. It exposes a single entry point that handles initialization, streaming and non-streaming completion requests, model discovery, and health checks by delegating to the appropriate underlying connector implementation.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `client`
- `ConnectorType`
- `LiteLLMClient`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/client/__init__.py` | This is an initialization file for the LiteLLM service client module. It acts as a public interfa… | `client` |
| `src/reinvention_ai_integration_hub/services/litellm_service/client/client.py` | Provides a unified client interface for LiteLLM model inference that abstracts connector selectio… | `ConnectorType`, `LiteLLMClient` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
