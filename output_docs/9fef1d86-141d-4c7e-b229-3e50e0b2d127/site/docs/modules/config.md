# Module — `config`

_Domain hint: `Multi-tenant AI agent integration hub — configuration and seed data for LLM routing, tenant provisioning, and agent marketplace`_

## Responsibility

Central repository of static JSON configuration and documentation for the Integration Hub. Holds sample seed data for tenants and agents, LiteLLM per-model parameter compatibility rules, context builder retrieval settings, and an example marketplace agent manifest. These files are consumed by downstream services and spikes — notably the `litellm_service` (for `model_config.json` routing rules), the HUB-006 shim, and multiple SHARED-001 spikes (api, enforcement, metadata, router) — to bootstrap database records, drive LLM routing behavior, and validate agent/tenant schemas.

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `model_config.json`
- `context_builder_config.json`
- `example_marketplace_agents.json`
- `README.md`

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
| `config/sample_agents.json` | This configuration file defines a registry of sample agents, each with metadata (name, descriptio… | — |
| `config/sample_tenant_configs.json` | Provides sample tenant configuration data in JSON format, defining settings for LiteLLM proxy int… | — |

---

See also: [Modules index](index.md) — every module in this run.
