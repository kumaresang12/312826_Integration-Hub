# Module — `config`

_Domain hint: `Multi-tenant AI/LLM integration hub configuration and agent marketplace`_

## Responsibility

Central repository of static JSON configuration files and sample data used across the platform, including LLM model parameter compatibility rules (`model_config.json`), context builder retrieval strategies (`context_builder_config.json`), marketplace agent asset templates (`example_marketplace_agents.json`), and sample tenant/agent registry data (`sample_tenant_configs.json`, `sample_agents.json`). Consumed by the `litellm_service` tests and multiple SHARED-001/HUB-006 spike modules (api, enforcement, metadata, router, shim) that read these files to bootstrap tenant configs, agent registries, and model routing/compatibility behavior.

## Public surface

- `model_config.json`
- `context_builder_config.json`
- `example_marketplace_agents.json`
- `sample_agents.json`
- `sample_tenant_configs.json`

## Collaborators

- `src/reinvention_ai_integration_hub/services/litellm_service/test`
- `spikes/HUB-006/shim`
- `spikes/SHARED-001/api`
- `spikes/SHARED-001/enforcement`
- `spikes/SHARED-001/metadata`
- `spikes/SHARED-001/router`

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

See also: [Modules index](index.md) — every module in this run.
