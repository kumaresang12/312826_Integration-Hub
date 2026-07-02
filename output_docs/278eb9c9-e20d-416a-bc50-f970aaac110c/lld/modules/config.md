# Module — `config` (LLD)

The `config` module serves as a zero-dependency configuration repository, exporting six JSON files and four scalar keys (`retrieval_strategy`, `max_context_chars`, `context_sources`, `project_context`, `chat_context`) that seed multi-tenant behavior, agent registrations, and model routing rules across the Integration Hub. With fan-in of six and fan-out of zero, it sits at the leaf of the dependency graph, consumed by `spikes/SHARED-001/api`, `spikes/SHARED-001/router`, `spikes/SHARED-001/enforcement`, `spikes/HUB-006/shim`, and the LiteLLM service test harness, yet depending on no other modules. This isolation ensures that changes to tenant defaults in `sample_tenant_configs.json` or provider parameter compatibility in `model_config.json` propagate outward without creating cyclic coupling or layering violations.

The public surface distinguishes between sample data (`sample_agents.json`, `example_marketplace_agents.json`) used for onboarding and documentation, and operational configuration (`context_builder_config.json`, `model_config.json`) that directly shapes runtime behavior—context retrieval windows, model family parameter mappings, and LiteLLM proxy endpoints. Dependents import these files at startup or during test fixture setup, treating the module as a static data plane that requires no side-effect surface or runtime initialization. The module's role as a composition root for configuration makes it a natural first stop when investigating tenant-specific issues or adding new model provider rules.

Detailed file-level purposes and the complete list of configuration artifacts appear in the Codebase Guide entry for `config`.

_Domain hint: `Multi-tenant AI/LLM integration hub configuration (agent marketplace, model routing, enterprise memory)`_

## Responsibility

Central repository for static JSON configuration and documentation used across the Integration Hub. Provides sample tenant settings (`sample_tenant_configs.json`) including LiteLLM proxy endpoints, caching, MCP servers, and allowed models; sample agent definitions (`sample_agents.json`) with A2A protocol cards; marketplace agent templates (`example_marketplace_agents.json`); LLM parameter compatibility rules per provider/model family (`model_config.json`); and context retrieval settings for the Enterprise Memory system (`context_builder_config.json`). Consumed by downstream components including the LiteLLM service tests, HUB-006 shim, and SHARED-001 spikes (api, enforcement, metadata, router) to seed multi-tenant behavior, agent registrations, and model routing rules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 10 symbol(s) |
| Collaborators | 6 |
| Fan-in | 6 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `example_marketplace_agents.json`
- `model_config.json`
- `context_builder_config.json`
- `retrieval_strategy`
- `max_context_chars`
- `context_sources`
- `project_context`
- `chat_context`

## Depended on by

_Modules that import from this one. Edits here ripple into each of them._

- [`spikes/HUB-006/shim`](./spikes__hub__006__shim.md)
- [`spikes/SHARED-001/api`](./spikes__shared__001__api.md)
- [`spikes/SHARED-001/enforcement`](./spikes__shared__001__enforcement.md)
- [`spikes/SHARED-001/metadata`](./spikes__shared__001__metadata.md)
- [`spikes/SHARED-001/router`](./spikes__shared__001__router.md)
- [`src/reinvention_ai_integration_hub/services/litellm_service/test`](./src__reinvention_ai_integration_hub__services__litellm_service__test.md)

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `config/README.md` | This README provides documentation for configuration files used to set up tenant and agent sample… | `Documentation of sample_tenant_configs.json structure`, `Documentation of sample_agents.json structure`, `Setup instructions for loading sample data`, … (+2) |
| `config/context_builder_config.json` | This configuration file defines the context builder settings for an enterprise memory system, spe… | `retrieval_strategy`, `max_context_chars`, `context_sources`, … (+2) |
| `config/example_marketplace_agents.json` | Defines a complete marketplace agent configuration template (Polymorphic Agent) with all metadata… | `Agent`, `Polymorphic Agent`, `AWS Bedrock` |
| `config/model_config.json` | Configuration file that defines parameter compatibility rules for different LLM providers and mod… | — |
| `config/sample_agents.json` | This configuration file defines sample agent profiles for the Integration Hub, specifying their m… | — |
| `config/sample_tenant_configs.json` | This is a configuration file that defines sample tenant-specific settings for a multi-tenant syst… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/config.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
