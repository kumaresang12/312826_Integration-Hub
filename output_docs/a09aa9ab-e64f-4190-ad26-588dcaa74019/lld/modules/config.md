# Module — `config` (LLD)

The `config` module serves as the system's centralized static configuration repository, exposing five JSON files that define multi-tenant routing behavior, LLM model parameter compatibility, context retrieval strategies, and marketplace agent templates. With a fan-in of 6 and fan-out of 0, this is a pure leaf module—no downstream dependencies—yet it anchors the bootstrap process for `src/reinvention_ai_integration_hub/services/litellm_service/test` and every spike module under `spikes/SHARED-001` (api, enforcement, metadata, router) and `spikes/HUB-006/shim`. The public surface consists entirely of JSON artifacts (`model_config.json`, `context_builder_config.json`, `example_marketplace_agents.json`, `sample_tenant_configs.json`, `sample_agents.json`) rather than code exports, making this a data-only dependency that upstream modules read at initialization or test setup.

Because collaborators span both production service layers and exploratory spikes, changes to these files ripple broadly across tenant configuration parsing, agent registry bootstraps, and LLM router compatibility checks. The absence of code means no runtime coupling through function calls, but the six dependent modules form a tight contract around the JSON schema and key presence—breakage here manifests as silent config mismatches or test failures rather than compile-time errors. The `model_config.json` file in particular governs which parameters the `litellm_service` proxies accept per provider, embedding provider-specific constraints that the enforcement and routing layers consume.

For the complete file inventory and schema documentation, consult the **Codebase Guide** entry for `config`, which enumerates all six configuration assets and their README.

_Domain hint: `Multi-tenant AI/LLM integration hub configuration and agent marketplace`_

## Responsibility

Central repository of static JSON configuration files and sample data used across the platform, including LLM model parameter compatibility rules (`model_config.json`), context builder retrieval strategies (`context_builder_config.json`), marketplace agent asset templates (`example_marketplace_agents.json`), and sample tenant/agent registry data (`sample_tenant_configs.json`, `sample_agents.json`). Consumed by the `litellm_service` tests and multiple SHARED-001/HUB-006 spike modules (api, enforcement, metadata, router, shim) that read these files to bootstrap tenant configs, agent registries, and model routing/compatibility behavior.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 5 symbol(s) |
| Collaborators | 6 |
| Fan-in | 6 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `model_config.json`
- `context_builder_config.json`
- `example_marketplace_agents.json`
- `sample_agents.json`
- `sample_tenant_configs.json`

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
| `config/README.md` | This README file documents the structure and usage of configuration files (sample_tenant_configs.… | `Documentation describing sample_tenant_configs.json structure`, `Documentation describing sample_agents.json structure`, `Usage instructions for loading and customizing sample data` |
| `config/context_builder_config.json` | This configuration file defines how the context builder retrieves and assembles context from vari… | `Context builder configuration`, `retrieval_strategies`, `context_sources`, … (+2) |
| `config/example_marketplace_agents.json` | Provides a complete example configuration for a marketplace agent asset, defining its metadata, c… | `Agent asset definition`, `Capabilities specification`, `ROI metrics`, … (+4) |
| `config/model_config.json` | Defines per-model parameter compatibility rules for LLM providers, specifying which parameters to… | — |
| `config/sample_agents.json` | This configuration file defines sample agent registry data, including agent metadata (names, desc… | — |
| `config/sample_tenant_configs.json` | Provides sample tenant configuration templates that specify LiteLLM proxy endpoints, cache settin… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/config.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
