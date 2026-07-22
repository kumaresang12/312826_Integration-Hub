# Module — `config`

_Domain hint: `Platform configuration and seed data for a multi-tenant AI agent orchestration/integration hub`_

## Responsibility

Central repository of static JSON configuration and documentation used to bootstrap and tune the Integration Hub platform. Holds sample seed data for tenants (`sample_tenant_configs.json`) and agents (`sample_agents.json`), a marketplace agent exemplar (`example_marketplace_agents.json`), the context-builder retrieval settings (`context_builder_config.json`), and per-model parameter compatibility rules for LiteLLM routing (`model_config.json`). It is consumed by downstream services and spikes — notably the `litellm_service` tests and the SHARED-001/HUB-006 spike modules (api, enforcement, metadata, router, shim) — which load these files to drive tenant setup, model routing decisions, and agent metadata catalogs.

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `context_builder_config.json`
- `model_config.json`
- `example_marketplace_agents.json`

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
| `config/README.md` | Documents the structure and usage of sample JSON configuration files (sample_tenant_configs.json… | — |
| `config/context_builder_config.json` | This JSON configuration file defines settings for a context builder system, specifying retrieval… | `enabled`, `retrieval_strategy`, `max_context_chars`, … (+5) |
| `config/example_marketplace_agents.json` | Defines a comprehensive example configuration for a marketplace agent, specifying all metadata, c… | `assetType`, `contributionType`, `stepName`, … (+14) |
| `config/model_config.json` | Defines per-model parameter compatibility rules for LiteLLM routing. Specifies which parameters t… | — |
| `config/sample_agents.json` | Provides configuration data for sample AI agents (orchestrator and architect) including their cap… | — |
| `config/sample_tenant_configs.json` | Provides sample tenant-specific configuration for 'ihtenant1', defining LiteLLM proxy endpoints,… | — |

---

See also: [Modules index](index.md) — every module in this run.
