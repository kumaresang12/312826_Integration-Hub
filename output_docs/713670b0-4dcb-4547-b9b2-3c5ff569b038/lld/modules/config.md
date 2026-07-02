# Module — `config` (LLD)

The `config` module sits at `config/` and serves as a pure data repository holding static JSON and Markdown assets that parameterize the Integration Hub platform across tenant, agent, model, and context dimensions. Its entire public surface—`sample_tenant_configs.json`, `sample_agents.json`, `context_builder_config.json`, `model_config.json`, `example_marketplace_agents.json`, and `README.md`—is declarative configuration with zero fan-out, making it a leaf module in the dependency graph. This zero-coupling stance ensures that seeding logic and runtime policy can evolve independently without forcing recompilation of the configuration data itself.

Six collaborators depend on these assets: the LiteLLM service test suite in `src/reinvention_ai_integration_hub/services/litellm_service/test`, the `shim` in `spikes/HUB-006`, and four SHARED-001 spike modules (`api`, `enforcement`, `metadata`, `router`). Each reads one or more JSON files at startup or test time to hydrate tenant registries, agent catalogs, LLM parameter compatibility tables, and context retrieval strategies. The fan-in of six reflects a design choice to centralize platform defaults in a single directory rather than scattering configuration fragments across the codebase, though it also means changes to `sample_tenant_configs.json` or `model_config.json` ripple through multiple downstream modules simultaneously.

For the file manifest and detailed explanations of each JSON schema, consult the **Codebase Guide** entry for `config`, which enumerates all six artifacts and links their purposes to the wider platform initialization flow.

_Domain hint: `Platform configuration for a multi-tenant AI/LLM Integration Hub (tenants, agents, model routing, context retrieval)`_

## Responsibility

Holds static JSON and Markdown configuration assets that seed and parameterize the Integration Hub platform, including sample tenant settings (`sample_tenant_configs.json`), sample agent registry entries (`sample_agents.json`), context retrieval strategy (`context_builder_config.json`), LLM model parameter compatibility rules (`model_config.json`), an example marketplace agent template (`example_marketplace_agents.json`), and a README explaining usage. It has no code dependencies of its own but is consumed by downstream modules such as the LiteLLM service tests and several SHARED-001/HUB-006 spike components (`api`, `enforcement`, `metadata`, `router`, `shim`) that read these files to configure tenants, agents, routing, and model behavior.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 6 symbol(s) |
| Collaborators | 6 |
| Fan-in | 6 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `context_builder_config.json`
- `model_config.json`
- `example_marketplace_agents.json`
- `README.md`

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
| `config/README.md` | This README file documents the structure and usage of JSON configuration files for sample tenant… | — |
| `config/context_builder_config.json` | This configuration file defines the context retrieval strategy and sources for an application. It… | `enabled`, `retrieval_strategy`, `max_context_chars`, … (+5) |
| `config/example_marketplace_agents.json` | This is a JSON configuration file that serves as an example template for defining marketplace age… | `Polymorphic Agent`, `assetType`, `stepName`, … (+21) |
| `config/model_config.json` | Configuration file that defines parameter compatibility rules for different LLM model families (O… | — |
| `config/sample_agents.json` | This configuration file defines a registry of sample agents for the Integration Hub system. It sp… | — |
| `config/sample_tenant_configs.json` | This file provides sample tenant configuration data in JSON format, defining tenant-specific sett… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/config.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
