# Module — `config`

_Domain hint: `Platform configuration for a multi-tenant AI/LLM Integration Hub (tenants, agents, model routing, context retrieval)`_

## Responsibility

Holds static JSON and Markdown configuration assets that seed and parameterize the Integration Hub platform, including sample tenant settings (`sample_tenant_configs.json`), sample agent registry entries (`sample_agents.json`), context retrieval strategy (`context_builder_config.json`), LLM model parameter compatibility rules (`model_config.json`), an example marketplace agent template (`example_marketplace_agents.json`), and a README explaining usage. It has no code dependencies of its own but is consumed by downstream modules such as the LiteLLM service tests and several SHARED-001/HUB-006 spike components (`api`, `enforcement`, `metadata`, `router`, `shim`) that read these files to configure tenants, agents, routing, and model behavior.

## Public surface

- `sample_tenant_configs.json`
- `sample_agents.json`
- `context_builder_config.json`
- `model_config.json`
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
| `config/README.md` | This README file documents the structure and usage of JSON configuration files for sample tenant… | — |
| `config/context_builder_config.json` | This configuration file defines the context retrieval strategy and sources for an application. It… | `enabled`, `retrieval_strategy`, `max_context_chars`, … (+5) |
| `config/example_marketplace_agents.json` | This is a JSON configuration file that serves as an example template for defining marketplace age… | `Polymorphic Agent`, `assetType`, `stepName`, … (+21) |
| `config/model_config.json` | Configuration file that defines parameter compatibility rules for different LLM model families (O… | — |
| `config/sample_agents.json` | This configuration file defines a registry of sample agents for the Integration Hub system. It sp… | — |
| `config/sample_tenant_configs.json` | This file provides sample tenant configuration data in JSON format, defining tenant-specific sett… | — |

---

See also: [Modules index](index.md) — every module in this run.
